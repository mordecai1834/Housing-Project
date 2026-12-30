import time
import pandas as pd
from datetime import datetime
from typing import Dict, Tuple, Any
from ingest.common import DRY_RUN_MISSING, calculate_sha256, http_get, logger, now_str, placeholder_df, resolve_latest_year, update_manifest
from pipeline_config import COUNTY_FIPS, COUNTY_NAME, HUD_TOKEN, RAW_DATA_DIR, STATE_FIPS


def get_hud_fmr() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    name = "HUD Fair Market Rent"
    curr_yr = datetime.now().year
    candidate_years = list(range(curr_yr, curr_yr - 6, -1))
    urls_attempted = []
    
    if DRY_RUN_MISSING or not HUD_TOKEN:
        msg = "MISSING: Skipped (--dry-run-missing)" if DRY_RUN_MISSING else "MISSING: HUD_API_TOKEN not set"
        st = {"source": name, "status": "MISSING", "method": "MANUAL", "fallback_step": "N/A", "reason": msg, "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": max(candidate_years)}
        update_manifest(name, {"source": name, "status": "MISSING", "method": "MANUAL", "reason": msg, "urls_attempted": urls_attempted, "retrieved_at": now_str(), "data_year_used": "N/A", "newest_year_attempted": max(candidate_years)})
        return placeholder_df(name, "MISSING", msg), st

    # Step 1: Dynamic County Entity ID Discovery via HUD API
    headers = {"Authorization": f"Bearer {HUD_TOKEN}"}
    entity_id = f"{STATE_FIPS}{COUNTY_FIPS.zfill(3)}99999"  # Default fallback
    entity_method = "FALLBACK"
    
    list_url = f"https://www.huduser.gov/hudapi/public/fmr/listCounties/{STATE_FIPS}"
    logger.info(f"Discovering HUD Entity ID from {list_url}...")
    r_list = http_get(list_url, headers=headers)
    if r_list and r_list.status_code == 200:
        try:
            counties_data = r_list.json()
            for co in counties_data:
                cname = str(co.get("county_name") or co.get("name") or "").lower()
                cfips = str(co.get("fips_code") or co.get("fips") or "")
                if COUNTY_NAME.lower() in cname or cfips.endswith(COUNTY_FIPS.zfill(3)):
                    entity_id = co.get("entity_id") or co.get("fips_code") or entity_id
                    entity_method = "VERIFY (Dynamic HUD List)"
                    logger.info(f"Resolved HUD Entity ID for {COUNTY_NAME} County: {entity_id} ({entity_method})")
                    break
        except Exception as e:
            logger.warning(f"Could not parse HUD county list: {e}")

    # Step 2: Year probing (curr_yr+1 down to curr_yr-5)
    def probe_hud_year(yr: int) -> Tuple[bool, Dict[str, Any], str]:
        req_url = f"https://www.huduser.gov/hudapi/public/fmr/data/{entity_id}?year={yr}"
        res = http_get(req_url, headers=headers)
        status_code = res.status_code if res else "TIMEOUT"
        urls_attempted.append({"url": req_url, "status": status_code})
        
        if not res or res.status_code != 200:
            return False, {}, f"HTTP {status_code}"
            
        try:
            raw_text = res.text
            # Print raw JSON keys and first 500 characters
            raw_json = res.json()
            logger.info(f"[HUD FMR Raw JSON Debug - Year {yr}] Top-level keys: {list(raw_json.keys())}")
            logger.info(f"[HUD FMR Raw JSON Debug - Year {yr}] First 500 chars: {raw_text[:500]}")
            
            data = raw_json.get("data", {})
            if not data:
                return False, {}, "Empty 'data' object in JSON"
            return True, {"data": data, "raw_text": raw_text, "url": req_url, "requested_year": yr}, "Valid FMR response"
        except Exception as e:
            return False, {}, f"Parse error: {e}"

    resolved_yr, newest_yr, payload, attempts = resolve_latest_year(name, candidate_years, probe_hud_year)
    
    if not payload:
        msg = f"FAILED: HUD FMR API failed for all candidate years ({candidate_years})"
        st = {"source": name, "status": "FAILED", "method": "DOWNLOAD", "fallback_step": "Step 1", "reason": msg, "file_used": "", "rows": 0, "retrieved_at": now_str(), "data_year_used": "None", "newest_year_attempted": newest_yr}
        update_manifest(name, {"source": name, "status": "FAILED", "method": "DOWNLOAD", "reason": msg, "urls_attempted": urls_attempted, "retrieved_at": now_str(), "data_year_used": "None", "newest_year_attempted": newest_yr})
        return placeholder_df(name, "FAILED", msg), st

    data = payload["data"]
    req_yr = payload["requested_year"]
    used_url = payload["url"]
    
    # Extract year safely or fallback to requested year
    actual_year = data.get("year") or str(req_yr)
    year_inferred = ("year" not in data)
    
    bd = data.get("basicdata")
    if isinstance(bd, list):
        bd = next((b for b in bd if str(b.get("zip_code", "")).lower().startswith("msa")), bd[0] if bd else {})
    elif not isinstance(bd, dict):
        bd = {}

    efficiency = bd.get("Efficiency") or bd.get("0_bed") or bd.get("0-Bedroom") or bd.get("efficiency")
    one_br = bd.get("One-Bedroom") or bd.get("1_bed") or bd.get("one_bedroom") or bd.get("1-Bedroom")
    two_br = bd.get("Two-Bedroom") or bd.get("2_bed") or bd.get("two_bedroom") or bd.get("2-Bedroom")
    three_br = bd.get("Three-Bedroom") or bd.get("3_bed") or bd.get("three_bedroom") or bd.get("3-Bedroom")
    four_br = bd.get("Four-Bedroom") or bd.get("4_bed") or bd.get("four_bedroom") or bd.get("4-Bedroom")

    df = pd.DataFrame([{
        "county_fips": f"{STATE_FIPS}{COUNTY_FIPS.zfill(3)}",
        "entity_id": entity_id,
        "entity_id_method": entity_method,
        "area_name": data.get("area_name") or data.get("county_name") or f"{COUNTY_NAME} County",
        "year": str(actual_year),
        "year_source": "inferred from request" if year_inferred else "data response",
        "efficiency": efficiency,
        "one_bedroom": one_br,
        "two_bedroom": two_br,
        "three_bedroom": three_br,
        "four_bedroom": four_br
    }])

    csv_path = RAW_DATA_DIR / "hud_fmr_raw.csv"
    df.to_csv(csv_path, index=False)
    
    note = f"FMR Year {actual_year} ({'year inferred from request' if year_inferred else 'from payload'}); Entity={entity_id} ({entity_method})"
    st = {
        "source": name, "status": "OK", "method": "DOWNLOAD", "fallback_step": "Step 1",
        "data_year_used": actual_year, "newest_year_attempted": newest_yr,
        "reason": note, "file_used": used_url, "rows": len(df), "retrieved_at": now_str()
    }
    update_manifest(name, {
        "source": name, "status": "OK", "method": "DOWNLOAD", "reason": note,
        "urls_attempted": urls_attempted, "url_or_file_used": used_url, "local_path": str(csv_path),
        "file_size_bytes": csv_path.stat().st_size, "file_modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(csv_path.stat().st_mtime)),
        "sha256": calculate_sha256(csv_path), "rows": len(df), "columns": list(df.columns),
        "data_year_used": str(actual_year), "newest_year_attempted": newest_yr,
        "warnings": ["year inferred from request"] if year_inferred else [], "retrieved_at": now_str()
    })
    return df, st
