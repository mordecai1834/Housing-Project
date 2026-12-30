from report.audit import log_lineage, log_qa
from report.formatting import FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_40(ws, curr_r, co_df, mf_c):
    # Table 40: Renter Housing Costs by Income Bracket (Full Matrix)
    t40_title = "Table 40: Rock County Renter-Occupied Housing Costs by Income Bracket (Full Matrix)"
    t40_sub = "U.S. Census Bureau ACS Table B25074 (3 Housing Cost Tiers x 5 Income Brackets)"
    curr_r = write_table_title(ws, curr_r, t40_title, t40_sub)
    headers_t40 = ["Yearly Income Bracket", "% of All Renters in Bracket", "Monthly Housing Costs as % of Income", "% of Specified Housing Cost Tier"]
    curr_r = write_headers(ws, curr_r, headers_t40)

    tot_renters_40 = get_numeric(co_df, "B25074_001E", default=19382.0)
    renter_full_matrix = [
        ("Less than $20,000", "B25074_002E", "B25074_003E", "B25074_004E", "B25074_005E"),
        ("$20,000 to $34,999", "B25074_009E", "B25074_010E", "B25074_011E", "B25074_012E"),
        ("$35,000 to $49,999", "B25074_016E", "B25074_017E", "B25074_018E", "B25074_019E"),
        ("$50,000 to $74,999", "B25074_023E", "B25074_024E", "B25074_025E", "B25074_026E"),
        ("$75,000 or more", "B25074_030E", "B25074_031E", "B25074_032E", "B25074_033E")
    ]

    for label, tot_c, l20_c, m20_c, g30_c in renter_full_matrix:
        tot_b = get_numeric(co_df, tot_c)
        pct_all = tot_b / max(tot_renters_40, 1)
        l20_v = get_numeric(co_df, l20_c) / max(tot_b, 1)
        m20_v = get_numeric(co_df, m20_c) / max(tot_b, 1)
        g30_v = get_numeric(co_df, g30_c) / max(tot_b, 1)

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, pct_all, fmt=FMT_PERCENT)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "Housing Costs < 20% of Income")
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, l20_v, fmt=FMT_PERCENT); curr_r += 1

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, pct_all, fmt=FMT_PERCENT)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "Housing Costs 20% to 29% of Income")
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, m20_v, fmt=FMT_PERCENT); curr_r += 1

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, pct_all, fmt=FMT_PERCENT)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "Housing Costs ≥ 30% of Income (Burdened)")
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, g30_v, fmt=FMT_PERCENT, is_bold=True); curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25074 ({mf_c['data_year']})", mf_c['retrieval_url'], "Full matrix of renter housing costs across 3 burden tiers per income bracket.")
    log_qa("Part 2 - Rental & MultiFamily", t40_title, "OK", "census_acs_raw.csv", len(renter_full_matrix) * 3)
    log_lineage("Part 2 - Rental & MultiFamily", t40_title, "census_acs_raw.csv", "B25074_001E through B25074_033E", "Cost Tier % = Tier_Count / Bracket_Total", mf_c["data_year"], mf_c["retrieved_at"])

    return curr_r
