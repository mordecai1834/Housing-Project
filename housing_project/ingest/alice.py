import time
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple, Any
from ingest.common import DRY_RUN_MISSING, EXTRA_TABS, FORCE_MANUAL, calculate_sha256, now_str, pick_column, placeholder_df, resolve_latest_year, resolve_manual_file, stream_download_file, update_manifest
from pipeline_config import DOWNLOADS_CACHE_DIR, RAW_DATA_DIR, SOURCE_URLS


def get_alice_data(df_munis: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "United For ALICE Wisconsin"
    cfg = SOURCE_URLS["alice"]
    curr_yr = datetime.now().year
    candidate_years = list(range(curr_yr, curr_yr - 4, -1))
    urls_attempted = []
    used_file = None
    method = "DOWNLOAD"
    step_used = "Step 1"
    temp_dest = DOWNLOADS_CACHE_DIR / "alice_latest.xlsx"
    warnings = []

    if DRY_RUN_MISSING:
        st = {"source": name, "status": "MISSING", "method": "MANUAL", "fallback_step": "N/A", "reason": "Skipped (--dry-run-missing)", "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": curr_yr}
        return placeholder_df(name, "MISSING", "Skipped (--dry-run-missing)"), st

    # Step 1: Probe Year Templates (curr_yr down to curr_yr-3)
    if not FORCE_MANUAL:
        def probe_alice_url(yr: int) -> Tuple[bool, Path, str]:
            t_url = cfg["url_template"].format(year=yr)
            ok, err, _ = stream_download_file(t_url, temp_dest, f"{name} Template {yr}")
            urls_attempted.append({"step": f"Step 1 ({yr})", "url": t_url, "status": 200 if ok else err})
            if ok and temp_dest.exists() and temp_dest.stat().st_size > 1000:
                return True, temp_dest, f"HTTP 200 from {t_url}"
            return False, temp_dest, f"Failed: {err}"

        res_yr, newest_yr, res_file, _ = resolve_latest_year(name, candidate_years, probe_alice_url)
        if res_file:
            used_file = res_file
            step_used = f"Step 1 (Year {res_yr} Template)"

    # Step 2: Legacy URL
    if not used_file and not FORCE_MANUAL and "legacy" in cfg:
        leg_url = cfg["legacy"]
        ok, err, _ = stream_download_file(leg_url, temp_dest, f"{name} Legacy")
        urls_attempted.append({"step": "Step 2 (Legacy)", "url": leg_url, "status": 200 if ok else err})
        if ok and temp_dest.exists() and temp_dest.stat().st_size > 1000:
            used_file = temp_dest
            step_used = "Step 2 (Legacy URL)"

    # Step 3: Manual Fallback
    if not used_file:
        local_f, _ = resolve_manual_file("alice")
        if local_f:
            used_file = local_f
            method = "MANUAL"
            step_used = f"Step 3 (Manual File: {local_f.name})"

    if not used_file:
        msg = f"MISSING: ALICE dataset not available"
        st = {"source": name, "status": "MISSING", "method": "FAILED", "fallback_step": "Step 4 (Failed)", "reason": msg, "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": curr_yr}
        update_manifest(name, {"source": name, "status": "MISSING", "method": "FAILED", "reason": msg, "urls_attempted": urls_attempted, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": curr_yr})
        return placeholder_df(name, "MISSING", msg), st

    # Read and parse ALICE data
    xl = pd.ExcelFile(used_file)
    data_sheets = {}
    for sh in xl.sheet_names:
        df_sh = xl.parse(sh, dtype=str)
        data_sheets[sh] = df_sh
        if sh != xl.sheet_names[0]:
            EXTRA_TABS[f"RAW_ALICE_{sh[:20]}"] = df_sh

    primary_df = data_sheets[xl.sheet_names[0]]
    
    # Read year column
    year_col = pick_column(primary_df, ["year", "data_year"], ["year"])
    detected_data_year = "Unknown"
    if year_col and not primary_df[year_col].dropna().empty:
        detected_data_year = str(primary_df[year_col].dropna().max())

    csv_path = RAW_DATA_DIR / "alice_wisconsin.csv"
    primary_df.to_csv(csv_path, index=False)
    
    note = f"Loaded via {step_used}; Data Year={detected_data_year}; {len(primary_df)} rows"
    st = {
        "source": name, "status": "OK", "method": method, "fallback_step": step_used,
        "data_year_used": detected_data_year, "newest_year_attempted": curr_yr,
        "reason": note, "file_used": str(used_file), "rows": len(primary_df), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": method, "reason": note, "urls_attempted": urls_attempted,
        "url_or_file_used": str(used_file), "local_path": str(csv_path), "file_size_bytes": used_file.stat().st_size,
        "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(used_file.stat().st_mtime)),
        "sha256": calculate_sha256(used_file), "rows": len(primary_df), "columns": list(primary_df.columns),
        "data_year_used": str(detected_data_year), "newest_year_attempted": curr_yr,
        "warnings": warnings, "retrieved_at": now_str()
    })
    return primary_df, st
