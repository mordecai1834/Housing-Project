import sys
import time
import hashlib
import logging
import argparse
import requests
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Callable
from pipeline_config import BACKOFF_FACTOR, DOWNLOADS_CACHE_DIR, MANIFESTS_DIR, MANUAL_DOWNLOADS_DIR, MANUAL_FILE_KEYWORDS, MAX_RETRIES, OUTPUT_DIR, PROJECT_DIR, RAW_DATA_DIR, REQUEST_TIMEOUT, USER_AGENT


parser = argparse.ArgumentParser(description="Wisconsin County Housing Data Ingestion Pipeline")
parser.add_argument("--dry-run-missing", action="store_true",
                    help="Skip all downloads & manual sources to verify pipeline completes with placeholders.")
parser.add_argument("--force-manual", action="store_true",
                    help="Skip all automated web downloads and use only files in MANUAL_DOWNLOADS_DIR.")
parser.add_argument("--simulate-year-change", action="store_true",
                    help="Deliberately break primary URLs for DOA and ALICE to verify fallback chains.")
parser.add_argument("--refresh", action="store_true",
                    help="Ignore Realtor.com cache age and force re-download.")
parser.add_argument("--test-doa", action="store_true",
                    help="Run only DOA County and DOA Municipal ingestion and exit.")
args, _ = parser.parse_known_args()

DRY_RUN_MISSING = args.dry_run_missing
FORCE_MANUAL = args.force_manual
SIMULATE_YEAR_CHANGE = args.simulate_year_change
REFRESH_CACHE = args.refresh
TEST_DOA = args.test_doa


for _d in (PROJECT_DIR, MANUAL_DOWNLOADS_DIR, RAW_DATA_DIR, OUTPUT_DIR, DOWNLOADS_CACHE_DIR, MANIFESTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


logger = logging.getLogger("HousingDataIngest")


RUN_START_TIME = datetime.now()


SOURCE_LOG: List[Dict[str, Any]] = []


MANIFEST_ENTRIES: Dict[str, Dict[str, Any]] = {}


EXTRA_TABS: Dict[str, pd.DataFrame] = {}


def now_str() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def calculate_sha256(filepath: Path) -> str:
    if not filepath.exists() or not filepath.is_file():
        return ""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def record_status(st: Dict[str, Any]) -> None:
    SOURCE_LOG.append({
        "Source": st.get("source", "Unknown"),
        "Status": st.get("status", "N/A"),
        "Data Year": str(st.get("data_year_used", "N/A")),
        "Method": st.get("method", "N/A"),
        "Fallback Step": st.get("fallback_step", "N/A"),
        "Rows": st.get("rows", 0),
        "URL / File Path": st.get("file_used", ""),
        "File Modified": st.get("file_modified", ""),
        "Retrieved At": st.get("retrieved_at", now_str()),
        "Reason / Note": st.get("reason", "")
    })


def update_manifest(source_name: str, entry: Dict[str, Any]) -> None:
    MANIFEST_ENTRIES[source_name] = entry


def placeholder_df(source: str, status: str, reason: str) -> pd.DataFrame:
    return pd.DataFrame([{"SOURCE": source, "STATUS": status, "REASON": reason}])


def print_download_instructions(source: str, page: str, what: str, keywords: List[str]) -> None:
    print(f"\n[DOWNLOAD INSTRUCTIONS] {source}")
    print(f"  Source page : {page}")
    print(f"  Download    : {what}")
    print(f"  Filename    : must contain ALL of {keywords} (no '~$*')")
    print(f"  Save folder : {MANUAL_DOWNLOADS_DIR}\n")


def http_get(url: str, params: Optional[Dict] = None, headers: Optional[Dict] = None,
             timeout: int = REQUEST_TIMEOUT, stream: bool = False) -> Optional[requests.Response]:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.get(url, params=params, headers=req_headers, timeout=timeout, stream=stream)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                wait = BACKOFF_FACTOR ** attempt
                logger.warning(f"HTTP {r.status_code} for {url}. Retrying in {wait}s ({attempt}/{MAX_RETRIES})...")
                time.sleep(wait)
                continue
            if r.status_code == 404:
                logger.warning(f"404 Not Found: {url}")
            else:
                logger.warning(f"HTTP {r.status_code} for {url}: {r.text[:150].strip()}")
            return r
        except requests.RequestException as e:
            wait = BACKOFF_FACTOR ** attempt
            logger.warning(f"Connection error for {url}: {e}. Retrying in {wait}s ({attempt}/{MAX_RETRIES})...")
            time.sleep(wait)
    logger.error(f"Failed after {MAX_RETRIES} attempts: {url}")
    return None


def stream_download_file(url: str, dest_path: Path, source_label: str = "") -> Tuple[bool, str, Optional[str]]:
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")
    try:
        r = http_get(url, stream=True, timeout=120)
        if not r or r.status_code != 200:
            status_code = r.status_code if r else "No Response"
            return False, f"HTTP {status_code}", None
        last_mod = r.headers.get("Last-Modified")
        total_bytes = 0
        last_print = 0
        with open(part_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=1048576):
                if chunk:
                    f.write(chunk)
                    total_bytes += len(chunk)
                    if total_bytes - last_print >= 52428800:
                        mb = total_bytes / (1024 * 1024)
                        logger.info(f"{source_label} download progress: {mb:.1f} MB...")
                        last_print = total_bytes
        if part_path.exists():
            if dest_path.exists():
                dest_path.unlink()
            part_path.rename(dest_path)
            return True, "", last_mod
        return False, "File write failed", None
    except Exception as e:
        if part_path.exists():
            part_path.unlink()
        return False, str(e), None


def resolve_manual_file(category: str) -> Tuple[Optional[Path], str]:
    if DRY_RUN_MISSING:
        logger.info(f"[DRY-RUN] Skipping manual lookup for '{category}'")
        return None, ""
    keywords = [k.lower() for k in MANUAL_FILE_KEYWORDS.get(category, [])]
    if not MANUAL_DOWNLOADS_DIR.exists():
        return None, ""
    cands = [p for p in MANUAL_DOWNLOADS_DIR.iterdir()
             if p.is_file() and not p.name.startswith("~$")
             and all(k in p.name.lower() for k in keywords)]
    if not cands:
        return None, ""
    cands.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    if len(cands) > 1:
        logger.info(f"[{category}] Multiple manual files found; using newest: {cands[0].name}")
    chosen = cands[0]
    return chosen, time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(chosen.stat().st_mtime))


def norm_digits(series: pd.Series, width: int) -> pd.Series:
    if series is None or len(series) == 0:
        return pd.Series(dtype=str)
    s = series.astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    s = s.str.replace(r"\D", "", regex=True)
    return s.str.zfill(width)


def pick_column(df: pd.DataFrame, exact: List[str], contains: List[str],
                avoid: Optional[List[str]] = None) -> Optional[str]:
    if df is None or df.empty:
        return None
    avoid = avoid or []
    lower = {c: str(c).lower().strip() for c in df.columns}
    for want in exact:
        for c, lc in lower.items():
            if lc == want:
                return c
    for want in contains:
        for c, lc in lower.items():
            if want in lc and not any(a in lc for a in avoid):
                return c
    return None


def run_source(name: str, fn: Callable, *a, **kw) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    try:
        return fn(*a, **kw)
    except Exception as e:
        logger.error(f"{name} crashed: {e}", exc_info=True)
        msg = f"FAILED: {type(e).__name__}: {e}"
        st = {
            "source": name, "status": "FAILED", "method": "FAILED", "fallback_step": "N/A",
            "reason": msg, "file_used": "", "rows": 0, "retrieved_at": now_str(),
            "data_year_used": "N/A", "newest_year_attempted": "N/A"
        }
        update_manifest(name, {
            "source": name, "status": "FAILED", "method": "FAILED", "reason": msg,
            "urls_attempted": [], "retrieved_at": now_str(),
            "data_year_used": "N/A", "newest_year_attempted": "N/A"
        })
        return placeholder_df(name, "FAILED", msg), st


def hard_stop(message: str) -> None:
    logger.critical("=" * 80)
    logger.critical(f"FATAL HARD STOP: {message}")
    logger.critical("=" * 80)
    sys.exit(1)


def resolve_latest_year(name: str, candidate_years: List[int], probe_fn: Callable[[int], Tuple[bool, Any, str]]) -> Tuple[Optional[int], int, Any, List[Dict[str, Any]]]:
    """
    Tries years from newest to oldest.
    Returns (resolved_year, newest_year_attempted, payload, attempts_log)
    """
    if not candidate_years:
        return None, datetime.now().year, None, []
    
    sorted_years = sorted(candidate_years, reverse=True)
    newest_attempted = sorted_years[0]
    attempts_log = []
    
    for yr in sorted_years:
        logger.info(f"[{name}] Probing year {yr}...")
        try:
            ok, payload, reason = probe_fn(yr)
            attempts_log.append({"year": yr, "success": ok, "reason": reason})
            if ok:
                logger.info(f"[{name}] Successfully resolved latest valid year: {yr}")
                return yr, newest_attempted, payload, attempts_log
            else:
                logger.warning(f"[{name}] Year {yr} failed: {reason}")
        except Exception as e:
            logger.warning(f"[{name}] Exception while probing year {yr}: {e}")
            attempts_log.append({"year": yr, "success": False, "reason": str(e)})
            
    logger.error(f"[{name}] All candidate years ({sorted_years}) failed.")
    return None, newest_attempted, None, attempts_log
