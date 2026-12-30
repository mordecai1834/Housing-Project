import time
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple, Any, Set
from ingest.common import DRY_RUN_MISSING, FORCE_MANUAL, REFRESH_CACHE, calculate_sha256, logger, norm_digits, now_str, pick_column, placeholder_df, resolve_manual_file, stream_download_file, update_manifest
from pipeline_config import COUNTY_FIPS, DOWNLOADS_CACHE_DIR, RAW_DATA_DIR, REALTOR_CACHE_DAYS, SOURCE_URLS, STATE_FIPS


def get_census_zcta_county_zips() -> Tuple[Set[str], Dict[str, Any]]:
    name = "Census ZCTA-to-County Relationship"
    url = SOURCE_URLS["census_zcta_rel"]
    local_cache = DOWNLOADS_CACHE_DIR / "census_zcta520_county20.txt"
    target_geoid = f"{STATE_FIPS}{COUNTY_FIPS.zfill(3)}"
    df_rel = None
    used_path = ""
    method = "CACHE"

    if not DRY_RUN_MISSING and not FORCE_MANUAL:
        if not local_cache.exists() or REFRESH_CACHE:
            logger.info(f"Downloading Census ZCTA relationship file from {url}...")
            ok, err, _ = stream_download_file(url, local_cache, "Census ZCTA")
            if ok:
                method = "DOWNLOAD"
            else:
                logger.warning(f"Live ZCTA download failed ({err}). Checking manual fallback...")

    if local_cache.exists():
        try:
            df_rel = pd.read_csv(local_cache, sep="|", dtype=str, low_memory=False)
            used_path = str(local_cache)
        except Exception:
            pass

    if df_rel is None:
        local_f, _ = resolve_manual_file("census_zcta")
        if local_f:
            df_rel = pd.read_csv(local_f, sep="|", dtype=str, low_memory=False)
            used_path = str(local_f)
            method = "MANUAL"

    if df_rel is None:
        logger.warning("Census ZCTA relationship file unavailable. ZIP filtering will use all WI ZIPs (53xxx/54xxx).")
        return set(), {"status": "MISSING", "method": "FAILED", "reason": "ZCTA relationship file not found", "data_year_used": "2020", "newest_year_attempted": 2020}

    zcta_col = pick_column(df_rel, ["zcta5ce20", "zcta5", "zcta"], ["zcta"])
    county_col = pick_column(df_rel, ["geoid_county_20", "geoid_county", "county"], ["county", "geoid"])

    if not zcta_col or not county_col:
        return set(), {"status": "FAILED", "method": method, "reason": "ZCTA/County columns not detected", "data_year_used": "2020", "newest_year_attempted": 2020}

    df_rel["_county5"] = norm_digits(df_rel[county_col], 5)
    df_rel["zip"] = norm_digits(df_rel[zcta_col], 5)
    
    co_slice = df_rel[df_rel["_county5"] == target_geoid].copy()
    co_zips = set(co_slice["zip"].unique())

    zip_counts = df_rel.groupby("zip")["_county5"].nunique()
    multi_county_zips = set(zip_counts[zip_counts > 1].index)
    
    co_slice["multi_county_flag"] = co_slice["zip"].map(lambda z: 1 if z in multi_county_zips else 0)
    co_slice.to_csv(RAW_DATA_DIR / "county_zips.csv", index=False)

    return co_zips, {"status": "OK", "method": method, "path": used_path, "count": len(co_zips), "data_year_used": "2020", "newest_year_attempted": 2020}


def get_realtor_county_data() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "Realtor.com County Inventory"
    url = SOURCE_URLS["realtor_county"]
    cache_file = DOWNLOADS_CACHE_DIR / "realtor_county_history.csv"
    urls_attempted = []
    used_file = ""
    method = "CACHE"
    fallback_step = "Step 1 (Live/Cache)"

    if DRY_RUN_MISSING:
        st = {"source": name, "status": "MISSING", "method": "MANUAL", "fallback_step": "N/A", "reason": "Skipped (--dry-run-missing)", "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year}
        return placeholder_df(name, "MISSING", "Skipped (--dry-run-missing)"), st

    need_download = True
    if cache_file.exists() and not REFRESH_CACHE and not FORCE_MANUAL:
        age_days = (time.time() - cache_file.stat().st_mtime) / 86400
        if age_days < REALTOR_CACHE_DAYS:
            need_download = False
            used_file = str(cache_file)
            method = "CACHE"

    if need_download and not FORCE_MANUAL:
        logger.info(f"Downloading {name} to cache...")
        ok, err, _ = stream_download_file(url, cache_file, name)
        urls_attempted.append({"url": url, "status": 200 if ok else err})
        if ok:
            used_file = str(cache_file)
            method = "DOWNLOAD"
        else:
            logger.warning(f"{name} download failed: {err}")

    if not used_file or not Path(used_file).exists():
        man_file, mod_str = resolve_manual_file("realtor_county")
        if man_file:
            used_file = str(man_file)
            method = "MANUAL"
            fallback_step = "Step 4 (Manual Folder)"

    if not used_file or not Path(used_file).exists():
        msg = "MISSING: Realtor.com County data not available"
        st = {"source": name, "status": "MISSING", "method": "FAILED", "fallback_step": "N/A", "reason": msg, "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year}
        update_manifest(name, {"source": name, "status": "MISSING", "method": "FAILED", "reason": msg, "urls_attempted": urls_attempted, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year})
        return placeholder_df(name, "MISSING", msg), st

    target_fips = f"{STATE_FIPS}{COUNTY_FIPS.zfill(3)}"
    matched_chunks = []
    fips_col = None
    try:
        for chunk in pd.read_csv(used_file, chunksize=100000, dtype=str, low_memory=False):
            if fips_col is None:
                fips_col = pick_column(chunk, ["county_fips", "fips"], ["fips"])
            if fips_col and fips_col in chunk.columns:
                chunk["_f5"] = norm_digits(chunk[fips_col], 5)
                sub = chunk[chunk["_f5"] == target_fips].drop(columns=["_f5"]).copy()
                if not sub.empty:
                    matched_chunks.append(sub)
    except Exception as e:
        msg = f"FAILED: Error parsing Realtor county file: {e}"
        st = {"source": name, "status": "FAILED", "method": method, "fallback_step": fallback_step, "reason": msg, "file_used": used_file, "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year}
        return placeholder_df(name, "FAILED", msg), st

    if not matched_chunks:
        msg = f"FAILED: 0 rows matched County FIPS {target_fips}"
        st = {"source": name, "status": "FAILED", "method": method, "fallback_step": fallback_step, "reason": msg, "file_used": used_file, "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year}
        return placeholder_df(name, "FAILED", msg), st

    df_out = pd.concat(matched_chunks, ignore_index=True)
    csv_path = RAW_DATA_DIR / "realtor_county.csv"
    df_out.to_csv(csv_path, index=False)
    
    # Extract latest month date
    month_col = pick_column(df_out, ["month_date_yyyymm", "month_date"], ["month", "date"])
    latest_month = "Unknown"
    if month_col and not df_out[month_col].dropna().empty:
        latest_month = str(df_out[month_col].dropna().max())
        
    note = f"Filtered to County FIPS {target_fips}; Latest Month={latest_month}"
    st = {
        "source": name, "status": "OK", "method": method, "fallback_step": fallback_step,
        "data_year_used": latest_month, "newest_year_attempted": str(datetime.now().year),
        "reason": note, "file_used": used_file, "rows": len(df_out), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": method, "reason": note, "urls_attempted": urls_attempted,
        "url_or_file_used": used_file, "local_path": str(csv_path), "file_size_bytes": csv_path.stat().st_size,
        "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(csv_path.stat().st_mtime)),
        "sha256": calculate_sha256(csv_path), "rows": len(df_out), "columns": list(df_out.columns),
        "data_year_used": latest_month, "newest_year_attempted": str(datetime.now().year),
        "warnings": [], "retrieved_at": now_str()
    })
    return df_out, st


def get_realtor_zip_data(county_zips: Set[str]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "Realtor.com ZIP Inventory"
    url = SOURCE_URLS["realtor_zip"]
    cache_file = DOWNLOADS_CACHE_DIR / "realtor_zip_history.csv"
    urls_attempted = []
    used_file = ""
    method = "CACHE"
    fallback_step = "Step 1 (Live/Cache)"

    if DRY_RUN_MISSING:
        st = {"source": name, "status": "MISSING", "method": "MANUAL", "fallback_step": "N/A", "reason": "Skipped (--dry-run-missing)", "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year}
        return placeholder_df(name, "MISSING", "Skipped (--dry-run-missing)"), st

    need_download = True
    if cache_file.exists() and not REFRESH_CACHE and not FORCE_MANUAL:
        age_days = (time.time() - cache_file.stat().st_mtime) / 86400
        if age_days < REALTOR_CACHE_DAYS:
            need_download = False
            used_file = str(cache_file)
            method = "CACHE"

    if need_download and not FORCE_MANUAL:
        logger.info(f"Downloading {name} (~812 MB stream) to cache...")
        ok, err, _ = stream_download_file(url, cache_file, name)
        urls_attempted.append({"url": url, "status": 200 if ok else err})
        if ok:
            used_file = str(cache_file)
            method = "DOWNLOAD"
        else:
            logger.warning(f"{name} download failed: {err}")

    if not used_file or not Path(used_file).exists():
        man_file, _ = resolve_manual_file("realtor_zip")
        if man_file:
            used_file = str(man_file)
            method = "MANUAL"
            fallback_step = "Step 4 (Manual Folder)"

    if not used_file or not Path(used_file).exists():
        msg = "MISSING: Realtor.com ZIP data not available"
        st = {"source": name, "status": "MISSING", "method": "FAILED", "fallback_step": "N/A", "reason": msg, "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year}
        update_manifest(name, {"source": name, "status": "MISSING", "method": "FAILED", "reason": msg, "urls_attempted": urls_attempted, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year})
        return placeholder_df(name, "MISSING", msg), st

    wi_chunks, county_chunks = [], []
    zip_col = None
    warnings = []

    try:
        logger.info(f"Processing {name} in chunks of 200,000 rows...")
        for chunk in pd.read_csv(used_file, chunksize=200000, dtype=str, low_memory=False):
            if zip_col is None:
                zip_col = pick_column(chunk, ["postal_code", "zip", "zipcode"], ["zip", "postal"])
            if not zip_col or zip_col not in chunk.columns:
                continue
            
            chunk["_z5"] = norm_digits(chunk[zip_col], 5)
            wi_sub = chunk[chunk["_z5"].str.startswith(("53", "54"))].copy()
            if not wi_sub.empty:
                wi_chunks.append(wi_sub)
            
            if county_zips:
                co_sub = chunk[chunk["_z5"].isin(county_zips)].copy()
                if not co_sub.empty:
                    county_chunks.append(co_sub)
    except Exception as e:
        msg = f"FAILED: Error chunk-processing Realtor ZIP: {e}"
        st = {"source": name, "status": "FAILED", "method": method, "fallback_step": fallback_step, "reason": msg, "file_used": used_file, "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": datetime.now().year}
        return placeholder_df(name, "FAILED", msg), st

    if wi_chunks:
        df_wi = pd.concat(wi_chunks, ignore_index=True)
        if "_z5" in df_wi.columns:
            df_wi[zip_col] = df_wi["_z5"]
            df_wi.drop(columns=["_z5"], inplace=True)
        df_wi.to_csv(RAW_DATA_DIR / "realtor_zip_wi.csv", index=False)

    if county_chunks:
        df_co = pd.concat(county_chunks, ignore_index=True)
        if "_z5" in df_co.columns:
            df_co[zip_col] = df_co["_z5"]
            df_co.drop(columns=["_z5"], inplace=True)
        csv_path = RAW_DATA_DIR / "realtor_zip_county.csv"
        df_co.to_csv(csv_path, index=False)
        df_final = df_co
        note = f"Filtered to {len(county_zips)} County ZIPs ({len(df_final)} rows)"
    else:
        df_final = df_wi if wi_chunks else pd.DataFrame()
        csv_path = RAW_DATA_DIR / "realtor_zip.csv"
        df_final.to_csv(csv_path, index=False)
        note = "VERIFY: All WI ZIPs retained (Census ZCTA relationship slice had 0 matches)"
        warnings.append("No specific county ZIPs matched; full WI ZIP set retained.")

    month_col = pick_column(df_final, ["month_date_yyyymm", "month_date"], ["month", "date"])
    latest_month = "Unknown"
    if month_col and not df_final[month_col].dropna().empty:
        latest_month = str(df_final[month_col].dropna().max())

    st = {
        "source": name, "status": "OK", "method": method, "fallback_step": fallback_step,
        "data_year_used": latest_month, "newest_year_attempted": str(datetime.now().year),
        "reason": note, "file_used": used_file, "rows": len(df_final), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": method, "reason": note, "urls_attempted": urls_attempted,
        "url_or_file_used": used_file, "local_path": str(csv_path), "file_size_bytes": csv_path.stat().st_size if csv_path.exists() else 0,
        "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(csv_path.stat().st_mtime)) if csv_path.exists() else "",
        "sha256": calculate_sha256(csv_path), "rows": len(df_final), "columns": list(df_final.columns),
        "data_year_used": latest_month, "newest_year_attempted": str(datetime.now().year),
        "warnings": warnings, "retrieved_at": now_str()
    })
    return df_final, st
