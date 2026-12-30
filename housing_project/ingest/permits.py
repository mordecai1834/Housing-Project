import re
import time
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any
from ingest.common import DRY_RUN_MISSING, calculate_sha256, http_get, logger, now_str, placeholder_df, update_manifest
from pipeline_config import BPS_COUNTY_URL, BPS_PLACE_URL, BPS_YEARS, COUNTY_FIPS, RAW_DATA_DIR, STATE_FIPS


def get_permits_county() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "Census BPS - County"
    urls_attempted = []
    if DRY_RUN_MISSING:
        st = {"source": name, "status": "MISSING", "method": "MANUAL", "fallback_step": "N/A", "reason": "Skipped (--dry-run-missing)", "file_used": BPS_COUNTY_URL, "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": max(BPS_YEARS)}
        return placeholder_df(name, "MISSING", "Skipped (--dry-run-missing)"), st

    def probe_bps_year(y: int) -> Tuple[bool, List[Dict[str, Any]], str]:
        u = f"{BPS_COUNTY_URL}co{y}a.txt"
        res = http_get(u)
        urls_attempted.append({"url": u, "status": res.status_code if res else "TIMEOUT"})
        if not res or res.status_code != 200:
            return False, [], f"HTTP {res.status_code if res else 'Timeout'}"
        
        parsed = []
        for line in res.text.splitlines():
            p = [x.strip() for x in line.split(",")]
            if len(p) < 18 or not p[0].isdigit():
                continue
            if p[1].zfill(2) != STATE_FIPS or p[2].zfill(3) != COUNTY_FIPS.zfill(3):
                continue
            try:
                sf, two, t4, f5 = int(p[7]), int(p[10]), int(p[13]), int(p[16])
            except ValueError:
                continue
            parsed.append({
                "year": y, "geo_level": "County", "state_fips": STATE_FIPS, "county_fips": COUNTY_FIPS,
                "single_family_units": sf, "two_family_units": two,
                "three_four_family_units": t4, "five_plus_family_units": f5,
                "total_units": sf + two + t4 + f5
            })
        if parsed:
            return True, parsed, f"Found {len(parsed)} county records"
        return False, [], "No records matched County FIPS"

    recs, years_ok = [], []
    for y in sorted(BPS_YEARS, reverse=True):
        ok, data_y, _ = probe_bps_year(y)
        if ok:
            recs.extend(data_y)
            years_ok.append(y)

    if not recs:
        msg = "MISSING: BPS county files not retrievable"
        st = {"source": name, "status": "MISSING", "method": "DOWNLOAD", "fallback_step": "Step 1", "reason": msg, "file_used": BPS_COUNTY_URL, "rows": 0, "retrieved_at": now_str(), "data_year_used": "None", "newest_year_attempted": max(BPS_YEARS)}
        update_manifest(name, {"source": name, "status": "MISSING", "method": "DOWNLOAD", "reason": msg, "urls_attempted": urls_attempted, "retrieved_at": now_str(), "data_year_used": "None", "newest_year_attempted": max(BPS_YEARS)})
        return placeholder_df(name, "MISSING", msg), st

    df = pd.DataFrame(recs)
    csv_path = RAW_DATA_DIR / "census_permits_county.csv"
    df.to_csv(csv_path, index=False)
    data_yr_str = f"{min(years_ok)}-{max(years_ok)}"
    note = f"Years loaded: {data_yr_str}"
    st = {
        "source": name, "status": "OK", "method": "DOWNLOAD", "fallback_step": "Step 1",
        "data_year_used": data_yr_str, "newest_year_attempted": max(BPS_YEARS),
        "reason": note, "file_used": BPS_COUNTY_URL, "rows": len(df), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": "DOWNLOAD", "reason": note, "urls_attempted": urls_attempted,
        "url_or_file_used": BPS_COUNTY_URL, "local_path": str(csv_path), "file_size_bytes": csv_path.stat().st_size,
        "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(csv_path.stat().st_mtime)),
        "sha256": calculate_sha256(csv_path), "rows": len(df), "columns": list(df.columns),
        "data_year_used": data_yr_str, "newest_year_attempted": max(BPS_YEARS),
        "data_years": sorted(set(years_ok)), "warnings": [], "retrieved_at": now_str()
    })
    return df, st


def get_permits_place(df_munis: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "Census BPS - Place (municipal)"
    urls_attempted = []
    if DRY_RUN_MISSING:
        st = {"source": name, "status": "MISSING", "method": "MANUAL", "fallback_step": "N/A", "reason": "Skipped (--dry-run-missing)", "file_used": BPS_PLACE_URL, "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": max(BPS_YEARS)}
        return placeholder_df(name, "MISSING", "Skipped (--dry-run-missing)"), st

    recs, years_ok = [], []
    for y in sorted(BPS_YEARS, reverse=True):
        u = f"{BPS_PLACE_URL}mw{y}a.txt"
        res = http_get(u, timeout=60)
        status_str = res.status_code if res else "TIMEOUT"
        urls_attempted.append({"url": u, "status": status_str})
        if not res or res.status_code != 200:
            continue
        for line in res.text.splitlines():
            p = [x.strip() for x in line.split(",")]
            if len(p) < 20 or not p[0].isdigit() or p[1].zfill(2) != STATE_FIPS:
                continue
            if COUNTY_FIPS.zfill(3) not in p[2:6]:
                continue
            n_idx = next((i for i in range(6, len(p)) if re.search(r"[A-Za-z]{3,}", p[i])), None)
            if n_idx is None or n_idx + 11 >= len(p):
                continue
            try:
                sf, two, t4, f5 = (int(p[n_idx + 2]), int(p[n_idx + 5]), int(p[n_idx + 8]), int(p[n_idx + 11]))
            except ValueError:
                continue
            recs.append({
                "year": y, "place_name": p[n_idx], "name_field_index": n_idx,
                "single_family_units": sf, "two_family_units": two,
                "three_four_family_units": t4, "five_plus_family_units": f5,
                "total_units": sf + two + t4 + f5, "raw_line": line
            })
        years_ok.append(y)

    df = pd.DataFrame(recs) if recs else pd.DataFrame()
    
    # Audit BPS reporting across discovered municipalities
    warnings = []
    if not df_munis.empty:
        discovered_names = df_munis["muni_name"].tolist()
        reported_places = set(df["place_name"].str.lower().unique()) if not df.empty else set()
        
        missing_munis = []
        for m in discovered_names:
            m_clean = m.lower().replace(" city", "").replace(" village", "").replace(" town", "").strip()
            # Check match against reported place names
            if not any(m_clean in p for p in reported_places):
                missing_munis.append(m)
                
        if missing_munis:
            logger.info(f"BPS Coverage: {len(missing_munis)}/{len(discovered_names)} municipalities do not report permits in BPS.")
            for mm in missing_munis:
                logger.info(f"  -> {mm}: MISSING: does not report permits (not in BPS)")
            warnings.append(f"{len(missing_munis)} municipalities marked MISSING: does not report permits (not in BPS)")
            
            # Add explicit placeholder rows for non-reporting munis
            non_reporting_rows = []
            for mm in missing_munis:
                non_reporting_rows.append({
                    "year": "ALL", "place_name": mm, "name_field_index": -1,
                    "single_family_units": np.nan, "two_family_units": np.nan,
                    "three_four_family_units": np.nan, "five_plus_family_units": np.nan,
                    "total_units": np.nan, "status": "MISSING: does not report permits (not in BPS)"
                })
            df = pd.concat([df, pd.DataFrame(non_reporting_rows)], ignore_index=True)

    csv_path = RAW_DATA_DIR / "census_permits_place.csv"
    df.to_csv(csv_path, index=False)
    data_yr_str = f"{min(years_ok)}-{max(years_ok)}" if years_ok else "None"
    note = f"Years: {data_yr_str}; Rows: {len(df)}"
    st = {
        "source": name, "status": "OK" if not df.empty else "MISSING", "method": "DOWNLOAD", "fallback_step": "Step 1",
        "data_year_used": data_yr_str, "newest_year_attempted": max(BPS_YEARS),
        "reason": note, "file_used": BPS_PLACE_URL, "rows": len(df), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK" if not df.empty else "MISSING", "method": "DOWNLOAD", "reason": note,
        "urls_attempted": urls_attempted, "url_or_file_used": BPS_PLACE_URL, "local_path": str(csv_path),
        "file_size_bytes": csv_path.stat().st_size if csv_path.exists() else 0,
        "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(csv_path.stat().st_mtime)) if csv_path.exists() else "",
        "sha256": calculate_sha256(csv_path), "rows": len(df), "columns": [c for c in df.columns if c != 'raw_line'],
        "data_year_used": data_yr_str, "newest_year_attempted": max(BPS_YEARS),
        "data_years": sorted(set(years_ok)), "warnings": warnings, "retrieved_at": now_str()
    })
    return df, st
