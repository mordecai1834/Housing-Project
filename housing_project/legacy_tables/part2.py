import pandas as pd
from report.loaders import get_manifest_source_info, load_raw_csv
from legacy_tables.table_34 import build_table_34
from legacy_tables.table_35 import build_table_35
from legacy_tables.table_36 import build_table_36
from legacy_tables.table_37 import build_table_37
from legacy_tables.table_38 import build_table_38
from legacy_tables.table_39 import build_table_39
from legacy_tables.table_40 import build_table_40


def build_part2_rental_tables(ws) -> int:
    curr_r = 1
    df_trends = load_raw_csv("census_acs_trends_long.csv")
    df_cur = load_raw_csv("census_acs_raw.csv")
    mf_t = get_manifest_source_info("Census ACS Historical Trends")
    mf_c = get_manifest_source_info("Census ACS 5-Year")
    co_df = df_cur[df_cur["geo_level"] == "County"] if not df_cur.empty else pd.DataFrame()

    curr_r, vintages = build_table_34(ws, curr_r, df_trends, df_cur, co_df, mf_t)
    curr_r = build_table_35(ws, curr_r, vintages, df_trends, df_cur, co_df, mf_t)
    curr_r = build_table_36(ws, curr_r, vintages, mf_t)
    curr_r = build_table_37(ws, curr_r, co_df, mf_c)
    curr_r = build_table_38(ws, curr_r, co_df, mf_c)
    curr_r = build_table_39(ws, curr_r, co_df, mf_c)
    curr_r = build_table_40(ws, curr_r, co_df, mf_c)

    return curr_r
