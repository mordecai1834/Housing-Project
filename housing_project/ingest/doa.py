import re
import time
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Any
from urllib.parse import urljoin, unquote
from ingest.common import DRY_RUN_MISSING, FORCE_MANUAL, SIMULATE_YEAR_CHANGE, calculate_sha256, http_get, logger, now_str, pick_column, placeholder_df, print_download_instructions, resolve_manual_file, stream_download_file, update_manifest
from pipeline_config import COUNTY_NAME, DOWNLOADS_CACHE_DIR, MANUAL_FILE_KEYWORDS, RAW_DATA_DIR, SOURCE_URLS


def scan_excel_all_sheets(path: Path, source_key: str, df_munis: pd.DataFrame) -> Tuple[bool, str, Dict[str, pd.DataFrame], Dict[str, Any]]:
    """
    Scans every sheet with header=None.
    Searches all cells for target county and municipality names.
    Detects header row by scanning for the row with the most 4-digit year columns (2020-2050).
    """
    if not path.exists() or path.stat().st_size < 1000:
        return False, "File empty or < 1KB", {}, {}

    try:
        xl = pd.ExcelFile(path)
        sheet_names = xl.sheet_names
    except Exception as e:
        return False, f"Cannot open with openpyxl/pandas: {e}", {}, {}

    muni_names = df_munis["muni_name"].tolist() if not df_munis.empty else []
    target_county_lower = COUNTY_NAME.lower()
    
    parsed_sheets = {}
    sheet_audit = {}
    total_county_hits = 0
    total_muni_hits = 0
    best_matching_sheet = None

    logger.info(f"--- Comprehensive Sheet Scan for {path.name} ({len(sheet_names)} sheets) ---")

    for sh in sheet_names:
        raw_df = xl.parse(sh, header=None, dtype=str)
        shape = raw_df.shape
        
        # 1. Detect header row by scanning for 4-digit years (2020-2050)
        max_years = 0
        best_header_idx = 0
        detected_year_cols = []
        
        for r_idx in range(min(30, len(raw_df))):
            row_vals = [str(x).strip() for x in raw_df.iloc[r_idx].dropna()]
            found_years = []
            for v in row_vals:
                yrs = re.findall(r"\b20[2-5]\d\b", v)
                found_years.extend(yrs)
            if len(found_years) > max_years:
                max_years = len(found_years)
                best_header_idx = r_idx
                detected_year_cols = sorted(set(found_years))
                
        # 2. Search EVERY cell across ALL columns for county and muni hits
        county_hits = 0
        muni_hits = 0
        
        all_text_series = raw_df.astype(str).values.flatten()
        for cell in all_text_series:
            c_low = cell.lower()
            if target_county_lower in c_low:
                county_hits += 1
            for m in muni_names:
                if m.lower() in c_low:
                    muni_hits += 1

        total_county_hits += county_hits
        total_muni_hits += muni_hits
        
        # Determine detected layout
        if shape[0] > 1 and max_years >= 3:
            layout_type = "Wide Format (Projections across columns)"
        elif shape[1] <= 5 and max_years >= 1:
            layout_type = "Long/Block Format"
        else:
            layout_type = "Tabular / Summary Sheet"
            
        logger.info(f"  [Sheet: '{sh}'] Shape: {shape} | Header Row: {best_header_idx} | Years: {detected_year_cols} | County Hits: {county_hits} | Muni Hits: {muni_hits} | Layout: {layout_type}")
        
        # Parse clean dataframe using detected header row
        clean_df = raw_df.iloc[best_header_idx + 1:].copy()
        clean_df.columns = [str(c).strip() for c in raw_df.iloc[best_header_idx]]
        clean_df["source_sheet"] = sh
        parsed_sheets[sh] = clean_df
        
        sheet_audit[sh] = {
            "shape": shape, "header_row": best_header_idx,
            "years_found": detected_year_cols,
            "county_hits": county_hits, "muni_hits": muni_hits,
            "layout": layout_type
        }
        
        if (source_key == "doa_county" and county_hits > 0) or (source_key == "doa_muni" and (muni_hits > 0 or county_hits > 0)):
            if best_matching_sheet is None:
                best_matching_sheet = sh

    audit_summary = {
        "total_county_hits": total_county_hits,
        "total_muni_hits": total_muni_hits,
        "best_matching_sheet": best_matching_sheet,
        "sheet_details": sheet_audit
    }

    if source_key == "doa_county":
        if total_county_hits == 0:
            return False, f"County '{COUNTY_NAME}' not found on ANY sheet", parsed_sheets, audit_summary
        return True, f"Valid DOA County File (matched on sheet '{best_matching_sheet}')", parsed_sheets, audit_summary
        
    elif source_key == "doa_muni":
        if total_muni_hits == 0 and total_county_hits == 0:
            return False, f"Neither county '{COUNTY_NAME}' nor municipalities found on ANY sheet", parsed_sheets, audit_summary
        return True, f"Valid DOA Muni File (matched on sheet '{best_matching_sheet}')", parsed_sheets, audit_summary

    return True, "Valid Excel File", parsed_sheets, audit_summary


def standardize_doa_county_projections(parsed_sheets: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Standardizes county household projections into long format (2020-2050)."""
    records = []
    target_low = COUNTY_NAME.lower()
    
    for sh, df in parsed_sheets.items():
        # Search rows containing county name
        for _, row in df.iterrows():
            row_str = " ".join([str(v) for v in row.values]).lower()
            if target_low in row_str:
                # Find year columns
                for col in df.columns:
                    col_str = str(col).strip()
                    if re.match(r"^20[2-5]\d$", col_str):
                        val = row[col]
                        try:
                            hh_val = float(str(val).replace(",", "").strip())
                        except (ValueError, TypeError):
                            hh_val = np.nan
                        records.append({
                            "name": f"{COUNTY_NAME} County",
                            "type": "County",
                            "county": COUNTY_NAME,
                            "year": int(col_str),
                            "households": hh_val,
                            "source_sheet": sh,
                            "raw_record": row.to_dict()
                        })
    if records:
        return pd.DataFrame(records)
    return pd.DataFrame()


def standardize_doa_muni_projections(parsed_sheets: Dict[str, pd.DataFrame], df_munis: pd.DataFrame) -> Tuple[pd.DataFrame, List[str], List[str]]:
    """Standardizes municipal household projections and audits municipality matches."""
    records = []
    discovered_munis = df_munis["muni_name"].tolist() if not df_munis.empty else []
    matched_munis = set()
    
    for sh, df in parsed_sheets.items():
        type_col = pick_column(df, ["type", "muni_type", "class"], ["type", "class"])
        county_col = pick_column(df, ["county", "co_name"], ["county"])
        
        for _, row in df.iterrows():
            row_str = " ".join([str(v) for v in row.values]).lower()
            
            # Check if this row matches one of our discovered municipalities
            for m in discovered_munis:
                m_clean = m.lower().replace(" city", "").replace(" village", "").replace(" town", "").strip()
                if m_clean in row_str:
                    matched_munis.add(m)
                    
                    # Extract year projections
                    for col in df.columns:
                        col_str = str(col).strip()
                        if re.match(r"^20[2-5]\d$", col_str):
                            val = row[col]
                            try:
                                hh_val = float(str(val).replace(",", "").strip())
                            except (ValueError, TypeError):
                                hh_val = np.nan
                            
                            m_type = row[type_col] if type_col else ("City" if " city" in m.lower() else "Village" if " village" in m.lower() else "Town")
                            co_val = row[county_col] if county_col else COUNTY_NAME
                            
                            records.append({
                                "name": m,
                                "type": m_type,
                                "county": co_val,
                                "year": int(col_str),
                                "households": hh_val,
                                "source_sheet": sh,
                                "raw_record": row.to_dict()
                            })
                            
    unmatched_munis = [m for m in discovered_munis if m not in matched_munis]
    df_out = pd.DataFrame(records) if records else pd.DataFrame()
    return df_out, list(matched_munis), unmatched_munis


def resolve_doa_source(name: str, source_key: str, df_munis: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Strict fallback chain with comprehensive sheet-by-sheet scanning for DOA datasets."""
    cfg = SOURCE_URLS[source_key]
    urls_attempted = []
    used_file = None
    method = "DOWNLOAD"
    step_used = "Step 1"
    temp_dest = DOWNLOADS_CACHE_DIR / f"{source_key}_latest.xlsx"
    warnings = []
    
    if DRY_RUN_MISSING:
        st = {"source": name, "status": "MISSING", "method": "MANUAL", "fallback_step": "N/A", "reason": "Skipped (--dry-run-missing)", "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "2020-2050", "newest_year_attempted": 2050}
        return placeholder_df(name, "MISSING", "Skipped (--dry-run-missing)"), st

    # Step 1: Primary URL
    if not FORCE_MANUAL:
        prim_url = "https://invalid.example.com/broken_test.xlsx" if SIMULATE_YEAR_CHANGE else cfg["primary"]
        logger.info(f"{name}: Trying Step 1 (Primary URL: {prim_url})...")
        ok, err, _ = stream_download_file(prim_url, temp_dest, f"{name} Step 1")
        urls_attempted.append({"step": "Step 1", "url": prim_url, "status": 200 if ok else err})
        if ok:
            valid, val_msg, parsed_sheets, audit = scan_excel_all_sheets(temp_dest, source_key, df_munis)
            if valid:
                used_file = temp_dest
                step_used = "Step 1 (Primary URL)"
            else:
                logger.warning(f"Step 1 rejected: {val_msg}")

    # Step 2: Scrape Landing Page
    if not used_file and not FORCE_MANUAL and "landing_page" in cfg:
        l_page = cfg["landing_page"]
        logger.info(f"{name}: Trying Step 2 (Scraping {l_page})...")
        kws = ["hh_proj", "co"] if source_key == "doa_county" else ["hh_proj", "muni"]
        r_page = http_get(l_page, timeout=20)
        if r_page and r_page.status_code == 200:
            raw_links = re.findall(r'href=["\']([^"\']+\.xlsx?[\?[^"\']*]?)["\']', r_page.text, re.IGNORECASE)
            for lk in raw_links:
                full_url = urljoin(l_page, lk)
                if all(k in unquote(full_url).lower() for k in kws):
                    ok, err, _ = stream_download_file(full_url, temp_dest, f"{name} Scraped")
                    urls_attempted.append({"step": "Step 2 (Scrape)", "url": full_url, "status": 200 if ok else err})
                    if ok:
                        valid, val_msg, parsed_sheets, audit = scan_excel_all_sheets(temp_dest, source_key, df_munis)
                        if valid:
                            used_file = temp_dest
                            step_used = f"Step 2 (Scraped: {full_url})"
                            break

    # Step 3: Local Manual Fallback
    if not used_file:
        local_f, mod_str = resolve_manual_file(source_key)
        if local_f:
            valid, val_msg, parsed_sheets, audit = scan_excel_all_sheets(local_f, source_key, df_munis)
            if valid:
                used_file = local_f
                method = "MANUAL"
                step_used = f"Step 3 (Manual File: {local_f.name})"

    # Failure
    if not used_file:
        msg = f"MISSING: All fallback steps failed for {name}"
        print_download_instructions(name, cfg.get("landing_page", "N/A"), "Official Excel Dataset", MANUAL_FILE_KEYWORDS[source_key])
        st = {"source": name, "status": "MISSING", "method": "FAILED", "fallback_step": "Step 4 (Failed)", "reason": msg, "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "2020-2050", "newest_year_attempted": 2050}
        update_manifest(name, {"source": name, "status": "MISSING", "method": "FAILED", "reason": msg, "urls_attempted": urls_attempted, "retrieved_at": now_str(), "data_year_used": "2020-2050", "newest_year_attempted": 2050})
        return placeholder_df(name, "MISSING", msg), st

    # Build standardized tables
    if source_key == "doa_county":
        df_std = standardize_doa_county_projections(parsed_sheets)
        csv_path = RAW_DATA_DIR / "doa_county_households.csv"
        df_std.to_csv(csv_path, index=False)
        note = f"Loaded via {step_used}; {len(df_std)} projection rows (2020-2050)"
    else:
        df_std, matched, unmatched = standardize_doa_muni_projections(parsed_sheets, df_munis)
        csv_path = RAW_DATA_DIR / "doa_muni_households.csv"
        df_std.to_csv(csv_path, index=False)
        logger.info(f"DOA Muni Coverage: {len(matched)}/{len(df_munis)} matched. Unmatched: {unmatched}")
        if unmatched:
            warnings.append(f"Unmatched MCDs in DOA: {unmatched[:5]}")
        note = f"Loaded via {step_used}; {len(matched)}/{len(df_munis)} munis matched ({len(df_std)} rows)"

    st = {
        "source": name, "status": "OK", "method": method, "fallback_step": step_used,
        "data_year_used": "2020-2050", "newest_year_attempted": 2050,
        "reason": note, "file_used": str(used_file), "rows": len(df_std), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": method, "fallback_step": step_used, "reason": note,
        "urls_attempted": urls_attempted, "url_or_file_used": str(used_file), "local_path": str(csv_path),
        "file_size_bytes": used_file.stat().st_size, "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(used_file.stat().st_mtime)),
        "sha256": calculate_sha256(used_file), "rows": len(df_std), "columns": list(df_std.columns),
        "data_year_used": "2020-2050", "newest_year_attempted": 2050,
        "warnings": warnings, "retrieved_at": now_str()
    })
    return df_std, st
