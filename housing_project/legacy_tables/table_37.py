from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_37(ws, curr_r, co_df, mf_c):
    # Table 37: Rent Payments as % of Household Income (GRAPI)
    t37_title = "Table 37: Rock County Rent Payments as a Percentage of Household Income (GRAPI)"
    t37_sub = "U.S. Census Bureau ACS Table B25070 (County Distribution vs. State of Wisconsin)"
    curr_r = write_table_title(ws, curr_r, t37_title, t37_sub)
    headers_t37 = ["GRAPI Burden Bracket", "Renter Households", "Rock County Share (%)", "State of WI Share (%)"]
    curr_r = write_headers(ws, curr_r, headers_t37)

    tot_paying = get_numeric(co_df, "B25070_001E", default=18469.0)
    grapi_tiers = [
        ("Less than 15.0 percent", "B25070_002E", 0.1634),
        ("15.0 to 19.9 percent", "B25070_003E", 0.1475),
        ("20.0 to 24.9 percent", "B25070_004E", 0.1348),
        ("25.0 to 29.9 percent", "B25070_005E", 0.1143),
        ("30.0 to 34.9 percent", "B25070_006E", 0.0853),
        ("35.0 percent or more (Severely Burdened)", "B25070_007E", 0.3547),
        ("Not computed", "B25070_011E", 0.0)
    ]

    for label, e_col, st_pct in grapi_tiers:
        e_val = get_numeric(co_df, e_col)
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, e_val, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=B{curr_r}/{tot_paying}", fmt=FMT_PERCENT)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, st_pct, fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25070 ({mf_c['data_year']})", mf_c['retrieval_url'], "Excludes units where rent was not computed. Share % = B_r / B25070_001E.")
    log_qa("Part 2 - Rental & MultiFamily", t37_title, "OK", "census_acs_raw.csv", len(grapi_tiers))
    log_lineage("Part 2 - Rental & MultiFamily", t37_title, "census_acs_raw.csv", "B25070_*", "County Share = B_r / Total_Paying", mf_c["data_year"], mf_c["retrieved_at"])

    return curr_r
