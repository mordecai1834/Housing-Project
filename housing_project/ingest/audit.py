import sys
import re
import time
import json
import requests
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple, Set
from ingest.common import DRY_RUN_MISSING, FORCE_MANUAL, MANIFEST_ENTRIES, REFRESH_CACHE, RUN_START_TIME, SIMULATE_YEAR_CHANGE, SOURCE_LOG, TEST_DOA, logger, now_str, record_status, update_manifest
from pipeline_config import COUNTY_FIPS, COUNTY_NAME, MANIFESTS_DIR, MANUAL_DOWNLOADS_DIR, MUNICIPALITY_GEOGRAPHY_MODE, PROJECT_DIR, RAW_DATA_DIR, REALTOR_CACHE_DAYS, STATE_FIPS


def get_script_info() -> Tuple[str, str]:
    candidates = []
    try:
        candidates.append(Path(globals().get("__file__") or ""))
    except Exception:
        pass
    try:
        if sys.argv and sys.argv[0]:
            candidates.append(Path(sys.argv[0]))
    except Exception:
        pass

    for p in candidates:
        try:
            if p.name and p.is_file():
                p = p.resolve()
                modified = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))
                return p.name, modified
        except Exception:
            continue
    return "01_ingest_housing_data.py", now_str()


def record_deprecated_sources():
    deprecated = [
        ("HUD-USPS ZIP Crosswalk", "DEPRECATED - replaced by Census ZCTA Relationship & automated ZIP matching"),
        ("WI DOR Real Estate Transfer Returns (RETR)", "DEPRECATED - replaced by ACS B25075/B25077 and Realtor.com"),
        ("WRA Housing Statistics", "DEPRECATED - replaced by Realtor.com Core Metrics")
    ]
    for src, reason in deprecated:
        st = {
            "source": src, "status": "DEPRECATED", "method": "DEPRECATED", "fallback_step": "N/A",
            "data_year_used": "N/A", "newest_year_attempted": "N/A",
            "reason": reason, "file_used": "N/A", "rows": 0, "retrieved_at": now_str()
        }
        record_status(st)
        update_manifest(src, {
            "source": src, "status": "DEPRECATED", "method": "DEPRECATED", "reason": reason,
            "urls_attempted": [], "retrieved_at": now_str(),
            "data_year_used": "N/A", "newest_year_attempted": "N/A"
        })


_ILLEGAL_EXCEL = re.compile(r"[\000-\010\013\014\016-\037]")


def clean_for_excel(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame([{"STATUS": "EMPTY"}])
    df = df.copy()
    seen, cols = {}, []
    for c in df.columns:
        c = str(c)
        seen[c] = seen.get(c, 0) + 1
        cols.append(c if seen[c] == 1 else f"{c}_{seen[c]}")
    df.columns = cols
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].map(lambda x: _ILLEGAL_EXCEL.sub("", str(x)) if isinstance(x, str) else x)
    return df


def safe_sheet_name(name: str, used: Set[str]) -> str:
    base = re.sub(r"[\[\]:*?/\\]", "_", name)[:31]
    cand, n = base, 2
    while cand in used:
        suffix = f"_{n}"
        cand = base[:31 - len(suffix)] + suffix
        n += 1
    used.add(cand)
    return cand


def write_run_manifest(vintage_used: int) -> Path:
    run_end_time = datetime.now()
    duration = (run_end_time - RUN_START_TIME).total_seconds()
    run_id = f"RUN_{RUN_START_TIME.strftime('%Y%m%d_%H%M%S')}"
    script_name_val, script_modified_val = get_script_info()

    counts = {"OK": 0, "CACHED": 0, "MISSING": 0, "FAILED": 0, "DEPRECATED": 0}
    for src, item in MANIFEST_ENTRIES.items():
        st = item.get("status", "N/A")
        meth = item.get("method", "N/A")
        if st == "OK" and meth == "CACHE":
            counts["CACHED"] += 1
        elif st in counts:
            counts[st] += 1

    manifest_data = {
        "run_id": run_id,
        "start_time": RUN_START_TIME.isoformat(),
        "end_time": run_end_time.isoformat(),
        "duration_seconds": round(duration, 2),
        "script_name": script_name_val,
        "script_modified": script_modified_val,
        "python_version": sys.version,
        "package_versions": {
            "pandas": pd.__version__,
            "requests": requests.__version__,
            "numpy": np.__version__
        },
        "flags_used": {
            "dry_run_missing": DRY_RUN_MISSING,
            "force_manual": FORCE_MANUAL,
            "simulate_year_change": SIMULATE_YEAR_CHANGE,
            "refresh": REFRESH_CACHE,
            "test_doa": TEST_DOA
        },
        "config": {
            "state_fips": STATE_FIPS,
            "county_fips": COUNTY_FIPS,
            "county_name": COUNTY_NAME,
            "acs_vintage_used": vintage_used,
            "municipality_geography_mode": MUNICIPALITY_GEOGRAPHY_MODE,
            "realtor_cache_days": REALTOR_CACHE_DAYS,
            "paths": {
                "project_dir": str(PROJECT_DIR),
                "manual_downloads_dir": str(MANUAL_DOWNLOADS_DIR),
                "raw_data_dir": str(RAW_DATA_DIR)
            }
        },
        "municipalities": {
            "count": len(pd.read_csv(RAW_DATA_DIR / "municipalities.csv")) if (RAW_DATA_DIR / "municipalities.csv").exists() else 0,
            "path": str(RAW_DATA_DIR / "municipalities.csv")
        },
        "overall_summary": counts,
        "sources": MANIFEST_ENTRIES
    }

    latest_json = RAW_DATA_DIR / "run_manifest.json"
    archive_json = MANIFESTS_DIR / f"run_manifest_{RUN_START_TIME.strftime('%Y%m%d_%H%M%S')}.json"

    with open(latest_json, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, indent=2)
    with open(archive_json, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, indent=2)

    logger.info(f"Wrote Run Manifest to {latest_json}")
    return latest_json


def generate_audit_workbook(data_dict: Dict[str, pd.DataFrame]) -> Path:
    excel_path = RAW_DATA_DIR / "Raw_Source_Data.xlsx"
    used: Set[str] = set()

    manifest_rows = []
    for src, item in MANIFEST_ENTRIES.items():
        manifest_rows.append({
            "Source": src,
            "Status": item.get("status", "N/A"),
            "Data Year": item.get("data_year_used", "N/A"),
            "Newest Year Attempted": item.get("newest_year_attempted", "N/A"),
            "Method": item.get("method", "N/A"),
            "Fallback Step": item.get("fallback_step", "N/A"),
            "Rows": item.get("rows", 0),
            "URL or File Used": item.get("url_or_file_used", ""),
            "File Modified": item.get("file_modified", ""),
            "SHA256": item.get("sha256", ""),
            "Warnings": "; ".join(item.get("warnings", [])),
            "Retrieved At": item.get("retrieved_at", "")
        })

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        clean_for_excel(pd.DataFrame(SOURCE_LOG)).to_excel(
            writer, sheet_name=safe_sheet_name("SOURCE_LOG", used), index=False)
        clean_for_excel(pd.DataFrame(manifest_rows)).to_excel(
            writer, sheet_name=safe_sheet_name("RUN_MANIFEST", used), index=False)
        for tab, df in data_dict.items():
            clean_for_excel(df).to_excel(writer, sheet_name=safe_sheet_name(tab, used), index=False)

    logger.info(f"Built consolidated Raw_Source_Data.xlsx ({len(used)} tabs)")
    return excel_path


def print_summary_table(manifest_path: Path):
    w = 125
    print("\n" + "=" * w)
    print(f"  PHASE 1 INGESTION SUMMARY — {COUNTY_NAME.upper()} COUNTY, WI (FIPS {STATE_FIPS}{COUNTY_FIPS})")
    print("=" * w)
    print(f"{'Source':<32} | {'Status':<10} | {'Data Year':<12} | {'Method':<9} | {'Fallback Step':<20} | {'Rows':>6} | Details")
    print("-" * w)

    for item in SOURCE_LOG:
        src = item["Source"][:31]
        stat = item["Status"][:10]
        dyr = str(item.get("Data Year", "N/A"))[:12]
        meth = item.get("Method", "N/A")[:9]
        step = item.get("Fallback Step", "N/A")[:19]
        rows = item.get("Rows", 0)
        det = str(item.get("Reason / Note", ""))[:20]
        print(f"{src:<32} | {stat:<10} | {dyr:<12} | {meth:<9} | {step:<20} | {rows:>6} | {det}")

    print("-" * w)
    print(f"Run Manifest JSON : {manifest_path.resolve()}")
    print(f"Master Excel Audit : {(RAW_DATA_DIR / 'Raw_Source_Data.xlsx').resolve()}")
    print("=" * w + "\n")
