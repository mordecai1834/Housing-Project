import re
import time
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from ingest.common import calculate_sha256, hard_stop, http_get, logger, now_str, placeholder_df, resolve_latest_year, update_manifest
from pipeline_config import ACS_TABLE_GROUPS, ACS_TREND_TABLES, ACS_VINTAGE, CENSUS_KEY, COUNTY_FIPS, COUNTY_NAME, MUNICIPALITY_GEOGRAPHY_MODE, RAW_DATA_DIR, STATE_FIPS


EST_COL = re.compile(r"^[BC]\d{5}[A-I]?_\d{3}E$")


MOE_COL = re.compile(r"^[BC]\d{5}[A-I]?_\d{3}M$")


def detect_acs_vintage() -> int:
    if ACS_VINTAGE:
        return int(ACS_VINTAGE)
    curr_yr = datetime.now().year
    
    def probe_vintage(y: int) -> Tuple[bool, int, str]:
        url = f"https://api.census.gov/data/{y}/acs/acs5"
        params = {"get": "NAME", "for": f"county:{COUNTY_FIPS}", "in": f"state:{STATE_FIPS}"}
        if CENSUS_KEY:
            params["key"] = CENSUS_KEY
        r = http_get(url, params=params)
        if r and r.status_code == 200:
            try:
                r.json()
                return True, y, "HTTP 200 & valid JSON"
            except ValueError:
                return False, y, "Invalid JSON response"
        return False, y, f"HTTP {r.status_code if r else 'Timeout'}"
    
    cands = list(range(curr_yr, 2019, -1))
    yr, newest, _, _ = resolve_latest_year("Census ACS Vintage Auto-Detect", cands, probe_vintage)
    if yr is not None:
        logger.info(f"Auto-detected active Census ACS 5-Year vintage: {yr}")
        return yr
        
    hard_stop("Could not reach any ACS 5-Year vintage. Verify internet connection and CENSUS_API_KEY.")
    return 0


def discover_municipalities(vintage: int) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "Census Municipality Discovery"
    url = f"https://api.census.gov/data/{vintage}/acs/acs5"
    params = {
        "get": "NAME,GEO_ID",
        "for": "county subdivision:*",
        "in": f"state:{STATE_FIPS} county:{COUNTY_FIPS}"
    }
    if CENSUS_KEY:
        params["key"] = CENSUS_KEY
    
    urls_attempted = [{"url": url, "status": "PENDING"}]
    r = http_get(url, params=params)
    if not r or r.status_code != 200:
        urls_attempted[0]["status"] = r.status_code if r else "FAILED"
        hard_stop(f"Census municipality discovery failed at {url}")
    
    urls_attempted[0]["status"] = 200
    try:
        data = r.json()
        hdr = data[0]
        recs = []
        for row in data[1:]:
            item = dict(zip(hdr, row))
            full = item["NAME"]
            clean = full.split(",")[0].strip()
            low = clean.lower()
            if low.endswith(" city"):
                mtype = "City"
            elif low.endswith(" village"):
                mtype = "Village"
            elif low.endswith(" town"):
                mtype = "Town"
            else:
                mtype = "Other"
            recs.append({
                "muni_name": clean, "full_name": full, "muni_type": mtype, "geo_level": "MCD",
                "state_fips": item.get("state", STATE_FIPS), "county_fips": item.get("county", COUNTY_FIPS),
                "mcd_fips": item.get("county subdivision", ""), "geo_id": item.get("GEO_ID", "")
            })
        df = pd.DataFrame(recs)
    except Exception as e:
        hard_stop(f"Error parsing Census discovery response: {e}")

    if df.empty:
        hard_stop("Census returned 0 municipalities for target county.")

    csv_path = RAW_DATA_DIR / "municipalities.csv"
    df.to_csv(csv_path, index=False)
    
    note = f"Discovered {len(df)} County Subdivisions (mode={MUNICIPALITY_GEOGRAPHY_MODE})"
    st = {
        "source": name, "status": "OK", "method": "DOWNLOAD", "fallback_step": "Step 1 (API)",
        "data_year_used": vintage, "newest_year_attempted": vintage,
        "reason": note, "file_used": url, "rows": len(df), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": "DOWNLOAD", "reason": note,
        "urls_attempted": urls_attempted, "url_or_file_used": url, "local_path": str(csv_path),
        "file_size_bytes": csv_path.stat().st_size, "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(csv_path.stat().st_mtime)),
        "sha256": calculate_sha256(csv_path), "rows": len(df), "columns": list(df.columns),
        "data_year_used": vintage, "newest_year_attempted": vintage,
        "warnings": [], "retrieved_at": now_str()
    })
    return df, st


def fetch_acs_group(base_url: str, group: str, geo_for: str, geo_in: str) -> Optional[pd.DataFrame]:
    params = {"get": f"group({group})", "for": geo_for, "in": geo_in}
    if CENSUS_KEY:
        params["key"] = CENSUS_KEY
    r = http_get(base_url, params=params, timeout=60)
    if not r or r.status_code != 200:
        return None
    try:
        data = r.json()
        df = pd.DataFrame(data[1:], columns=data[0])
    except Exception:
        return None
    keep = [c for c in df.columns if EST_COL.match(c) or MOE_COL.match(c) or not re.match(r"^[BC]\d{5}", c)]
    if "GEO_ID" in df.columns:
        return df[keep].set_index("GEO_ID")
    return df[keep]


def pull_acs_geography(base_url: str, geo_for: str, geo_in: str) -> Tuple[pd.DataFrame, List[str], Dict[str, Any]]:
    base = None
    failed = []
    table_stats = {}
    
    for g in ACS_TABLE_GROUPS:
        d = fetch_acs_group(base_url, g, geo_for, geo_in)
        if d is None:
            failed.append(g)
            table_stats[g] = {"requested": "group", "returned": 0, "status": "FAILED"}
            continue
        
        returned_cols = [c for c in d.columns if EST_COL.match(c) or MOE_COL.match(c)]
        table_stats[g] = {"requested": "group", "returned": len(returned_cols), "status": "OK"}
        
        if base is None:
            base = d
        else:
            new_cols = [c for c in d.columns if c not in base.columns]
            base = base.join(d[new_cols], how="outer")
            
    if base is None:
        return pd.DataFrame(), failed, table_stats
    
    # Process numeric conversion, suppressed codes, and MOE reliability flags
    est_cols = [c for c in base.columns if EST_COL.match(c)]
    moe_cols = [c for c in base.columns if MOE_COL.match(c)]
    
    for c in est_cols:
        base[c] = pd.to_numeric(base[c], errors="coerce")
        base.loc[base[c] <= -555555555, c] = np.nan
        
    for c in moe_cols:
        base[c] = pd.to_numeric(base[c], errors="coerce")
        base.loc[base[c] <= -555555555, c] = np.nan
        
    return base.reset_index(), failed, table_stats


def get_census_acs(vintage: int, df_munis: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "Census ACS 5-Year"
    base_url = f"https://api.census.gov/data/{vintage}/acs/acs5"
    urls_attempted = [{"url": base_url, "status": "EXECUTING"}]

    logger.info(f"Pulling County-level ACS for FIPS {STATE_FIPS}{COUNTY_FIPS}...")
    county_df, f1, stats_co = pull_acs_geography(base_url, f"county:{COUNTY_FIPS}", f"state:{STATE_FIPS}")
    if county_df.empty:
        hard_stop(f"County-level Census ACS pull returned no data for FIPS {STATE_FIPS}{COUNTY_FIPS}")
    county_df["geo_level"] = "County"
    county_df["muni_name"] = f"{COUNTY_NAME} County"
    county_df["geography_mode_used"] = "county"

    logger.info(f"Pulling MCD-level ACS for {COUNTY_NAME} County subdivisions...")
    mcd_df, f2, stats_mcd = pull_acs_geography(base_url, "county subdivision:*", f"state:{STATE_FIPS} county:{COUNTY_FIPS}")
    if not mcd_df.empty:
        mcd_df["geo_level"] = "MCD"
        mcd_df["muni_name"] = mcd_df["NAME"].astype(str).str.split(",").str[0].str.strip()
        mcd_df["geography_mode_used"] = "county_subdivision"

    # Whole Municipality Mode: resolve cities/villages crossing county lines via place geography
    place_recs = []
    if MUNICIPALITY_GEOGRAPHY_MODE == "whole_muni" and not df_munis.empty:
        city_village_munis = df_munis[df_munis["muni_type"].isin(["City", "Village"])].copy()
        if not city_village_munis.empty:
            logger.info("MUNICIPALITY_GEOGRAPHY_MODE='whole_muni': Pulling state:55 place:* for cross-county places...")
            place_df, f3, _ = pull_acs_geography(base_url, "place:*", f"state:{STATE_FIPS}")
            if not place_df.empty:
                place_df["clean_name"] = place_df["NAME"].astype(str).str.split(",").str[0].str.strip()
                for _, mrow in city_village_munis.iterrows():
                    mname = mrow["muni_name"]
                    # Match place by clean name
                    matched = place_df[place_df["clean_name"].str.lower() == mname.lower()]
                    if not matched.empty:
                        row_p = matched.iloc[0].to_dict()
                        row_p["geo_level"] = "Place"
                        row_p["muni_name"] = mname
                        row_p["geography_mode_used"] = "whole_muni_place"
                        place_recs.append(row_p)
                        logger.info(f"  [Geography: whole_muni] {mname} resolved to whole-place geography.")
                    else:
                        logger.warning(f"  [Geography: whole_muni] {mname} NOT found in place geography; falling back to county-part MCD.")
    
    frames_to_combine = [county_df]
    if place_recs:
        p_df = pd.DataFrame(place_recs).drop(columns=["clean_name"], errors="ignore")
        # MCDs excluding whole-muni replaced ones
        place_names = set(p_df["muni_name"].unique())
        filtered_mcd = mcd_df[~mcd_df["muni_name"].isin(place_names)].copy()
        frames_to_combine.extend([filtered_mcd, p_df])
    else:
        frames_to_combine.append(mcd_df)

    df = pd.concat(frames_to_combine, ignore_index=True)
    df["acs_vintage"] = vintage
    
    # Reliability Flags and Missing Annotations
    warnings = []
    reliability_flags = []
    for c in [col for col in df.columns if EST_COL.match(col)]:
        moe_col = c.replace("E", "M")
        if moe_col in df.columns:
            # MOE > 50% of estimate
            high_moe = (df[moe_col] > 0) & (df[c] > 0) & ((df[moe_col] / df[c]) > 0.5)
            if high_moe.any():
                reliability_flags.append(f"{c}: {high_moe.sum()} records with MOE > 50% (LOW RELIABILITY)")

    logger.info(f"ACS Ingestion completed. Final DataFrame shape: {df.shape} ({len(df.columns)} columns across {len(df)} rows)")
    for t_name, t_stat in stats_co.items():
        logger.info(f"  ACS Table {t_name}: {t_stat.get('returned', 0)} variables returned (Status: {t_stat.get('status')})")

    csv_path = RAW_DATA_DIR / "census_acs_raw.csv"
    df.to_csv(csv_path, index=False)

    note = f"Vintage {vintage}; {len(df)} rows ({df.shape[1]} cols); Whole Muni={MUNICIPALITY_GEOGRAPHY_MODE}"
    st = {
        "source": name, "status": "OK", "method": "DOWNLOAD", "fallback_step": "Step 1 (API)",
        "data_year_used": vintage, "newest_year_attempted": vintage,
        "reason": note, "file_used": base_url, "rows": len(df), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": "DOWNLOAD", "reason": note,
        "urls_attempted": urls_attempted, "url_or_file_used": base_url, "local_path": str(csv_path),
        "file_size_bytes": csv_path.stat().st_size, "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(csv_path.stat().st_mtime)),
        "sha256": calculate_sha256(csv_path), "rows": len(df), "columns": list(df.columns),
        "data_year_used": vintage, "newest_year_attempted": vintage,
        "warnings": warnings + reliability_flags[:10], "retrieved_at": now_str()
    })
    return df, st


def get_census_acs_trends(latest_vintage: int) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Pulls historical non-overlapping 5-year vintages for B25001, B11001, B25003."""
    name = "Census ACS Historical Trends"
    target_vintages = [latest_vintage, latest_vintage - 5, latest_vintage - 10, latest_vintage - 15, latest_vintage - 20]
    trend_rows = []
    vintages_ok = []
    vintages_failed = []

    logger.info(f"Pulling historical ACS trend tables ({ACS_TREND_TABLES}) for vintages: {target_vintages}...")
    for v in target_vintages:
        v_url = f"https://api.census.gov/data/{v}/acs/acs5"
        v_base, failed, _ = pull_acs_geography(v_url, f"county:{COUNTY_FIPS}", f"state:{STATE_FIPS}")
        if not v_base.empty:
            v_base["vintage"] = v
            v_base["geo_level"] = "County"
            v_base["muni_name"] = f"{COUNTY_NAME} County"
            trend_rows.append(v_base)
            vintages_ok.append(v)
            logger.info(f"  Historical Vintage {v}: OK ({len(v_base)} rows)")
        else:
            vintages_failed.append(v)
            logger.warning(f"  Historical Vintage {v}: FAILED or not published")

    if trend_rows:
        df_trends = pd.concat(trend_rows, ignore_index=True)
    else:
        df_trends = placeholder_df(name, "FAILED", f"No historical vintages retrieved: {vintages_failed}")

    csv_path = RAW_DATA_DIR / "census_acs_trends_long.csv"
    df_trends.to_csv(csv_path, index=False)
    note = f"Vintages loaded: {vintages_ok}; Failed: {vintages_failed}"
    st = {
        "source": name, "status": "OK" if vintages_ok else "FAILED", "method": "DOWNLOAD", "fallback_step": "Step 1",
        "data_year_used": f"{min(vintages_ok)}-{max(vintages_ok)}" if vintages_ok else "None",
        "newest_year_attempted": max(target_vintages),
        "reason": note, "file_used": f"Census ACS ({vintages_ok})", "rows": len(df_trends), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK" if vintages_ok else "FAILED", "method": "DOWNLOAD", "reason": note,
        "urls_attempted": [], "url_or_file_used": f"https://api.census.gov/data/[vintages]/acs/acs5",
        "local_path": str(csv_path), "file_size_bytes": csv_path.stat().st_size if csv_path.exists() else 0,
        "rows": len(df_trends), "data_year_used": str(vintages_ok), "newest_year_attempted": max(target_vintages),
        "retrieved_at": now_str()
    })
    return df_trends, st
