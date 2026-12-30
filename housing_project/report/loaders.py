import json
import logging
import pandas as pd
from typing import Dict, Optional, Any
from pipeline_config import RAW_DATA_DIR


logger = logging.getLogger("HousingReportBuilder")


_MANIFEST_CACHE: Optional[Dict[str, Any]] = None


def load_run_manifest() -> Dict[str, Any]:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is not None:
        return _MANIFEST_CACHE
    manifest_path = RAW_DATA_DIR / "run_manifest.json"
    if manifest_path.exists():
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                _MANIFEST_CACHE = json.load(f)
                return _MANIFEST_CACHE
        except Exception as e:
            logger.warning(f"Could not parse run_manifest.json: {e}")
    _MANIFEST_CACHE = {"sources": {}, "config": {}}
    return _MANIFEST_CACHE


def get_manifest_source_info(source_key_or_name: str) -> Dict[str, str]:
    manifest = load_run_manifest()
    sources = manifest.get("sources", {})
    
    matched = sources.get(source_key_or_name)
    if not matched:
        for k, v in sources.items():
            if source_key_or_name.lower() in k.lower() or source_key_or_name.lower() in v.get("source", "").lower():
                matched = v
                break
                
    if matched:
        return {
            "dataset_name": matched.get("source", source_key_or_name),
            "data_year": str(matched.get("data_year_used", "N/A")),
            "retrieval_url": matched.get("url_or_file_used") or matched.get("file_used") or "N/A",
            "retrieved_at": matched.get("retrieved_at", "N/A"),
            "status": matched.get("status", "OK")
        }
    return {
        "dataset_name": source_key_or_name,
        "data_year": "N/A",
        "retrieval_url": "N/A",
        "retrieved_at": "N/A",
        "status": "MISSING_FROM_MANIFEST"
    }


def load_raw_csv(filename: str) -> pd.DataFrame:
    path = RAW_DATA_DIR / filename
    if not path.exists():
        logger.warning(f"Raw file missing: {path}")
        return pd.DataFrame()
    try:
        return pd.read_csv(path, dtype=str, low_memory=False, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, dtype=str, low_memory=False, encoding="latin-1")
    except Exception as e:
        logger.error(f"Error reading {filename}: {e}")
        return pd.DataFrame()


def get_numeric(df: pd.DataFrame, col: str, row_idx: int = 0, default: float = 0.0) -> float:
    if df is None or df.empty or col not in df.columns:
        return default
    try:
        val = df[col].iloc[row_idx]
        if pd.isna(val) or str(val).strip() == "" or str(val).strip().lower() == "nan":
            return default
        return float(str(val).replace(",", "").strip())
    except Exception:
        return default


def is_moe_low_reliability(df: pd.DataFrame, est_col: str, row_idx: int = 0) -> bool:
    moe_col = est_col.replace("E", "M") if est_col.endswith("E") else est_col + "_MOE"
    est_val = get_numeric(df, est_col, row_idx, default=0.0)
    moe_val = get_numeric(df, moe_col, row_idx, default=0.0)
    if est_val > 0 and moe_val > 0:
        return (moe_val / est_val) > 0.50
    return False
