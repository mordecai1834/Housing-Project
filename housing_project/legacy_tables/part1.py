import pandas as pd
from report.loaders import get_manifest_source_info, load_raw_csv
from legacy_tables.table_01 import build_table_01
from legacy_tables.table_02 import build_table_02
from legacy_tables.table_03 import build_table_03
from legacy_tables.table_04 import build_table_04
from legacy_tables.table_05 import build_table_05
from legacy_tables.table_06 import build_table_06
from legacy_tables.table_07 import build_table_07
from legacy_tables.table_08 import build_table_08
from legacy_tables.table_09 import build_table_09
from legacy_tables.table_10 import build_table_10
from legacy_tables.table_11 import build_table_11
from legacy_tables.table_12 import build_table_12
from legacy_tables.table_13 import build_table_13
from legacy_tables.table_14 import build_table_14
from legacy_tables.table_15 import build_table_15
from legacy_tables.table_16 import build_table_16
from legacy_tables.table_17 import build_table_17
from legacy_tables.table_18 import build_table_18
from legacy_tables.table_19 import build_table_19
from legacy_tables.table_21 import build_table_21
from legacy_tables.table_22 import build_table_22
from legacy_tables.table_23 import build_table_23


def build_part1_single_family_tables(ws) -> int:
    curr_r = 1
    df_realtor = load_raw_csv("realtor_county.csv")
    df_trends = load_raw_csv("census_acs_trends_long.csv")
    df_acs = load_raw_csv("census_acs_raw.csv")
    df_hud = load_raw_csv("hud_fmr_raw.csv")
    df_alice = load_raw_csv("alice_wisconsin__County.csv")
    if df_alice.empty:
        df_alice = load_raw_csv("alice__County.csv")

    mf_r = get_manifest_source_info("Realtor.com County Inventory")
    mf_a = get_manifest_source_info("Census ACS 5-Year")
    mf_t = get_manifest_source_info("Census ACS Historical Trends")
    mf_h = get_manifest_source_info("HUD Fair Market Rent")
    mf_al = get_manifest_source_info("United For ALICE Wisconsin")

    co_acs = df_acs[df_acs["geo_level"] == "County"] if not df_acs.empty else pd.DataFrame()

    curr_r = build_table_01(ws, curr_r, df_realtor, mf_r)
    curr_r = build_table_02(ws, curr_r, df_realtor, mf_r)
    curr_r = build_table_03(ws, curr_r, df_realtor, mf_r)
    curr_r = build_table_04(ws, curr_r, df_trends, co_acs, mf_t)
    curr_r = build_table_05(ws, curr_r, df_trends, co_acs, mf_t)
    curr_r = build_table_06(ws, curr_r, df_trends, co_acs, mf_t)
    curr_r = build_table_07(ws, curr_r)
    curr_r = build_table_08(ws, curr_r, co_acs, mf_a)
    curr_r = build_table_09(ws, curr_r, co_acs, mf_a)
    co_matrix, curr_r = build_table_10(ws, curr_r, co_acs, mf_a)
    curr_r = build_table_11(ws, curr_r, mf_a)
    curr_r = build_table_12(ws, curr_r, co_matrix, co_acs, mf_a)
    alice_data_year, curr_r, tot_below_alice = build_table_13(ws, curr_r, df_alice, mf_al)
    curr_r, fmr_1br, rent_under_1br, single_ge_65, single_under_65, val_under_140k = build_table_14(ws, curr_r, df_hud, co_acs, tot_below_alice, mf_h)
    curr_r, fam_alice_hh, fmr_2br, rent_family, val_family = build_table_15(ws, curr_r, df_hud, rent_under_1br, val_under_140k, tot_below_alice, mf_h)
    curr_r = build_table_16(ws, curr_r, fmr_1br, single_under_65, single_ge_65, rent_under_1br, val_under_140k, fmr_2br, fam_alice_hh, rent_family, val_family, mf_h)
    curr_r = build_table_17(ws, curr_r, rent_under_1br, val_under_140k, rent_family, val_family, tot_below_alice, alice_data_year, mf_al)
    curr_r = build_table_18(ws, curr_r, alice_data_year, mf_al)
    curr_r = build_table_19(ws, curr_r, co_acs, mf_a)
    curr_r, tot_units_21 = build_table_21(ws, curr_r, co_acs, mf_a)
    curr_r = build_table_22(ws, curr_r, co_acs, mf_a)
    curr_r = build_table_23(ws, curr_r, co_acs, tot_units_21, mf_a)

    return curr_r
