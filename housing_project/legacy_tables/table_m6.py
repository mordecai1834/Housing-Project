from report.audit import log_lineage
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_m6(m_name, ws, curr_r, muni_acs, tot_renters_m5, raw_bundle, ws_title):
    # Table M6: Gross Rent as a % of Household Income (GRAPI)
    t_m6_title = f"Table M6: {m_name} Gross Rent as a % of Household Income (GRAPI)"
    curr_r = write_table_title(ws, curr_r, t_m6_title, "U.S. Census Bureau ACS Table B25070")
    headers_m6 = ["GRAPI Burden Tier", "Estimate Households", "% of Total Renters"]
    curr_r = write_headers(ws, curr_r, headers_m6)

    grapi_m6_tiers = [
        ("Less than 15.0 percent", "B25070_002E"),
        ("15.0 to 19.9 percent", "B25070_003E"),
        ("20.0 to 24.9 percent", "B25070_004E"),
        ("25.0 to 29.9 percent", "B25070_005E"),
        ("30.0 to 34.9 percent", "B25070_006E"),
        ("35.0 percent or more (Severely Burdened)", "B25070_007E")
    ]

    for label, e_c in grapi_m6_tiers:
        e_v = get_numeric(muni_acs, e_c)
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label, is_bold=("30.0" in label or "35.0" in label))
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, e_v, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=B{curr_r}/{tot_renters_m5 if tot_renters_m5 > 0 else 1}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25070 ({raw_bundle['mf_acs']['data_year']})", raw_bundle['mf_acs']['retrieval_url'], "GRAPI measures monthly rent relative to gross household income.")
    log_lineage(ws_title, t_m6_title, "census_acs_raw.csv", "B25070_*", "% = B_r / Total_Renters", raw_bundle['mf_acs']['data_year'], raw_bundle['mf_acs']['retrieved_at'])

    return curr_r
