import pandas as pd
from report.loaders import get_manifest_source_info, load_raw_csv
from legacy_tables.table_24 import build_table_24
from legacy_tables.table_25 import build_table_25
from legacy_tables.table_26 import build_table_26
from legacy_tables.table_29 import build_table_29
from legacy_tables.table_30 import build_table_30
from legacy_tables.table_31 import build_table_31
from legacy_tables.table_32 import build_table_32
from legacy_tables.table_33 import build_table_33


def build_part1_1_projections_tables(ws) -> int:
    curr_r = 1
    df_trends = load_raw_csv("census_acs_trends_long.csv")
    df_doa_co = load_raw_csv("doa_county_households.csv")
    df_bps = load_raw_csv("census_permits_county.csv")
    df_acs = load_raw_csv("census_acs_raw.csv")

    mf_doa = get_manifest_source_info("WI DOA County Projections")
    mf_t = get_manifest_source_info("Census ACS Historical Trends")
    mf_bps = get_manifest_source_info("Census BPS - County")
    mf_a = get_manifest_source_info("Census ACS 5-Year")

    co_acs = df_acs[df_acs["geo_level"] == "County"] if not df_acs.empty else pd.DataFrame()

    curr_r = build_table_24(ws, curr_r, df_bps, mf_bps)
    curr_r = build_table_25(ws, curr_r, co_acs, mf_a)
    curr_r = build_table_26(ws, curr_r, df_trends, df_doa_co, mf_doa)
    curr_r = build_table_29(ws, curr_r, mf_doa)
    curr_r, owner_pct, renter_pct, tot_occ = build_table_30(ws, curr_r, co_acs, mf_doa)
    curr_r = build_table_31(ws, curr_r, tot_occ, owner_pct, renter_pct, mf_doa)
    curr_r, units_built_total = build_table_32(ws, curr_r, co_acs, mf_doa)
    curr_r = build_table_33(ws, curr_r, units_built_total, mf_a)

    return curr_r
