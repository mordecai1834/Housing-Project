import pandas as pd
from typing import Dict
from ingest.alice import get_alice_data
from ingest.audit import generate_audit_workbook, print_summary_table, record_deprecated_sources, write_run_manifest
from ingest.census_acs import detect_acs_vintage, discover_municipalities, get_census_acs, get_census_acs_trends
from ingest.common import DRY_RUN_MISSING, EXTRA_TABS, FORCE_MANUAL, REFRESH_CACHE, TEST_DOA, logger, record_status, run_source
from ingest.doa import resolve_doa_source
from ingest.hud_fmr import get_hud_fmr
from ingest.permits import get_permits_county, get_permits_place
from ingest.realtor import get_census_zcta_county_zips, get_realtor_county_data, get_realtor_zip_data


def main():
    logger.info(f"Starting Phase 1 Pipeline | DryRun={DRY_RUN_MISSING} | ForceManual={FORCE_MANUAL} | Refresh={REFRESH_CACHE} | TestDOA={TEST_DOA}")
    tabs: Dict[str, pd.DataFrame] = {}
    vintage_used = 2022

    try:
        # Step 1: Deprecated Sources Note
        record_deprecated_sources()

        # Step 2: Critical Census Hard-Stops & Muni Discovery
        vintage_used = detect_acs_vintage()
        df_munis, st_muni = discover_municipalities(vintage_used)
        record_status(st_muni)
        tabs["RAW_MUNICIPALITIES"] = df_munis

        # Standalone DOA Execution Mode
        if TEST_DOA:
            logger.info("Executing in --test-doa mode: running DOA County and DOA Municipal loaders only...")
            df_doa_co, st_doa_co = run_source("WI DOA County Projections", resolve_doa_source, "WI DOA County Projections", "doa_county", df_munis)
            record_status(st_doa_co)
            tabs["RAW_DOA_COUNTY"] = df_doa_co

            df_doa_mu, st_doa_mu = run_source("WI DOA Municipal Projections", resolve_doa_source, "WI DOA Municipal Projections", "doa_muni", df_munis)
            record_status(st_doa_mu)
            tabs["RAW_DOA_MUNI"] = df_doa_mu

            generate_audit_workbook(tabs)
            return

        # Step 3: ACS Current & Multi-Vintage Trends
        df_acs, st_acs = get_census_acs(vintage_used, df_munis)
        record_status(st_acs)
        tabs["RAW_CENSUS_ACS"] = df_acs

        df_trends, st_trends = get_census_acs_trends(vintage_used)
        record_status(st_trends)
        tabs["RAW_CENSUS_ACS_TRENDS"] = df_trends

        # Step 4: Permits (County & Municipal Place)
        df_bps_co, st_bps_co = run_source("Census BPS - County", get_permits_county)
        record_status(st_bps_co)
        tabs["RAW_PERMITS_COUNTY"] = df_bps_co

        df_bps_pl, st_bps_pl = run_source("Census BPS - Place (municipal)", get_permits_place, df_munis)
        record_status(st_bps_pl)
        tabs["RAW_PERMITS_PLACE"] = df_bps_pl.drop(columns=["raw_line"], errors="ignore")

        # Step 5: HUD FMR (Dynamic Entity + Probed Year)
        df_fmr, st_fmr = run_source("HUD Fair Market Rent", get_hud_fmr)
        record_status(st_fmr)
        tabs["RAW_HUD_FMR"] = df_fmr

        # Step 6: Census ZCTA & Realtor.com Ingestion
        co_zips, _ = get_census_zcta_county_zips()

        df_realtor_co, st_realtor_co = run_source("Realtor.com County Inventory", get_realtor_county_data)
        record_status(st_realtor_co)
        tabs["RAW_REALTOR_COUNTY"] = df_realtor_co

        df_realtor_zip, st_realtor_zip = run_source("Realtor.com ZIP Inventory", get_realtor_zip_data, co_zips)
        record_status(st_realtor_zip)
        tabs["RAW_REALTOR_ZIP"] = df_realtor_zip

        # Step 7: DOA Projections (County & Muni split)
        df_doa_co, st_doa_co = run_source("WI DOA County Projections", resolve_doa_source, "WI DOA County Projections", "doa_county", df_munis)
        record_status(st_doa_co)
        tabs["RAW_DOA_COUNTY"] = df_doa_co

        df_doa_mu, st_doa_mu = run_source("WI DOA Municipal Projections", resolve_doa_source, "WI DOA Municipal Projections", "doa_muni", df_munis)
        record_status(st_doa_mu)
        tabs["RAW_DOA_MUNI"] = df_doa_mu

        # Step 8: United For ALICE
        df_alice, st_alice = run_source("United For ALICE Wisconsin", get_alice_data, df_munis)
        record_status(st_alice)
        tabs["RAW_ALICE"] = df_alice

        # Merge Extra Extracted Sheets
        tabs.update(EXTRA_TABS)

        # Build Master Audit Workbook
        generate_audit_workbook(tabs)

    finally:
        # Guarantee run_manifest.json is created even on early interruption
        manifest_path = write_run_manifest(vintage_used)
        print_summary_table(manifest_path)
