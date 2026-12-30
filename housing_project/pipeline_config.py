import os
from datetime import datetime
from pathlib import Path
import local_secrets
from dotenv import load_dotenv


# ---- Paths -------------------------------------------------------------------
PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")
MANUAL_DOWNLOADS_DIR = PROJECT_DIR / "Manual Data"
RAW_DATA_DIR = PROJECT_DIR / "raw_data"
OUTPUT_DIR = PROJECT_DIR / "output"
DOWNLOADS_CACHE_DIR = RAW_DATA_DIR / "downloads"
MANIFESTS_DIR = RAW_DATA_DIR / "manifests"

# ---- Target Geography --------------------------------------------------------
STATE_FIPS = "55"        # Wisconsin
COUNTY_FIPS = "105"      # Rock County (Swap to '127' for Walworth, '025' for Dane, etc.)
COUNTY_NAME = "Rock"
ACS_VINTAGE = None       # None = auto-detect newest available published ACS 5-year vintage
MUNICIPALITY_GEOGRAPHY_MODE = "whole_muni"   # "whole_muni" vs "county_part"
REALTOR_CACHE_DAYS = 30  # Maximum age in days before re-downloading Realtor CSVs

# ---- API Credentials ---------------------------------------------------------
CENSUS_API_KEY = os.getenv("CENSUS_API_KEY", local_secrets.CENSUS_API_KEY)
HUD_API_TOKEN = os.getenv("HUD_API_TOKEN", local_secrets.HUD_API_TOKEN)

def _clean_token(val: str) -> str:
    v = (val or "").strip()
    return "" if (not v or v.upper().startswith("YOUR_")) else v

CENSUS_KEY = _clean_token(CENSUS_API_KEY)
HUD_TOKEN = _clean_token(HUD_API_TOKEN)

# ---- Source URLs -------------------------------------------------------------
SOURCE_URLS = {
    "doa_county": {
        "primary": "https://doa.wi.gov/DIR/HH_Proj_Co_State_2020-2050.xlsx",
        "landing_page": "https://doa.wi.gov/Pages/LocalGovtsGrants/Population_Projections.aspx"
    },
    "doa_muni": {
        "primary": "https://doa.wi.gov/DIR/HH_Proj_Muni_2020-2050.xlsx",
        "landing_page": "https://doa.wi.gov/Pages/LocalGovtsGrants/Population_Projections.aspx"
    },
    "alice": {
        "primary": "https://www.unitedforalice.org/Attachments/StateDataSheet/2026%20ALICE%20-%20Wisconsin%20Data%20Sheet.xlsx",
        "url_template": "https://www.unitedforalice.org/Attachments/StateDataSheet/{year}%20ALICE%20-%20Wisconsin%20Data%20Sheet.xlsx",
        "legacy": "https://www.unitedforalice.org/Attachments/StateDataSheet/DataSheet_WI.xlsx",
        "landing_page": "https://www.unitedforalice.org/wisconsin"
    },
    "realtor_county": "https://econdata.s3-us-west-2.amazonaws.com/Reports/Core/RDC_Inventory_Core_Metrics_County_History.csv",
    "realtor_zip": "https://econdata.s3-us-west-2.amazonaws.com/Reports/Core/RDC_Inventory_Core_Metrics_Zip_History.csv",
    "census_zcta_rel": "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt"
}
# Manual File Keyword Matchers (ALL keywords in list must be in filename; case-insensitive)
MANUAL_FILE_KEYWORDS = {
    "doa_county": ["hh_proj_co"],
    "doa_muni": ["hh_proj_muni"],
    "alice": ["alice", "wisconsin"],
    "realtor_county": ["realtor", "county"],
    "realtor_zip": ["realtor", "zip"],
    "bps": ["permit"],
    "census_zcta": ["zcta", "county"]
}
# Census BPS
BPS_YEARS = list(range(2014, datetime.now().year + 1))
BPS_COUNTY_URL = "https://www2.census.gov/econ/bps/County/"
BPS_PLACE_URL = "https://www2.census.gov/econ/bps/Place/Midwest%20Region/"
# Core ACS Table Groups
ACS_TABLE_GROUPS = [
    "B25002", "B25003", "B25004", "B25024", "B25034", "B25063", "B25064",
    "B25070", "B25074", "B25075", "B25077", "B25087", "B25091", "B19001", "B19013", "B19037"
]
ACS_TREND_TABLES = ["B25001", "B11001", "B25003"]
MAX_RETRIES = 3
BACKOFF_FACTOR = 2
REQUEST_TIMEOUT = 30
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
REPORT_OUTPUT_EXCEL = OUTPUT_DIR / "Housing_Report_Tables.xlsx"
# External Survey & Policy Benchmarks

NAR_CONFIG = {
    "edition": "2026 Profile of Home Buyers and Sellers (NAR)",
    "survey_period": "July 2025 - June 2026",
    "source_url": "https://www.nar.realtor/infographics/2026-profile-of-home-buyers-and-sellers-infographics",
    "geography": "United States (national benchmark, not Rock County)",
    "user_verified": False,
    "first_time": {
        "share_pct": 0.22,
        "median_age": 40,
        "median_income": 100000,
        "median_down_payment_pct": 0.09,
        "all_cash_pct": 0.10,
    },
    "repeat": {
        "share_pct": 0.78,
        "median_age": 62,
        "median_income": 127000,
        "median_down_payment_pct": 0.19,
        "all_cash_pct": 0.30,
    }
}

POVERTY_GUIDELINES_2026 = {   # HHS ASPE Benchmarks
    "source_url": "https://aspe.hhs.gov/poverty-guidelines",
    "single_adult": 15960,
    "family_of_3": 27320,
    "family_of_4": 33000,
}
