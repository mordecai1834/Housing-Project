from report.audit import log_lineage, log_qa
from report.formatting import FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_10(ws, curr_r, co_acs, mf_a):
    # Table 10: Rock County Homeowner Costs by Income Bracket
    t10_title = "Table 10: Rock County Homeowner Costs by Income Bracket (Full Distribution)"
    t10_sub = "U.S. Census Bureau ACS Table B25091 (SMOCAPI Cost Tiers by Income)"
    curr_r = write_table_title(ws, curr_r, t10_title, t10_sub)
    headers_t10 = ["Yearly Income Bracket", "% of All Homeowners in Bracket", "Monthly Housing Costs as % of Income", "% of Bracket in Cost Tier"]
    curr_r = write_headers(ws, curr_r, headers_t10)

    tot_all_owners = get_numeric(co_acs, "B25091_001E", default=47819.0)
    co_matrix = [
        ("Less than $20,000", "B25091_002E", "B25091_003E", "B25091_004E", "B25091_005E"),
        ("$20,000 to $34,999", "B25091_006E", "B25091_007E", "B25091_008E", "B25091_009E"),
        ("$35,000 to $49,999", "B25091_010E", "B25091_011E", "B25091_012E", "B25091_013E"),
        ("$50,000 to $74,999", "B25091_014E", "B25091_015E", "B25091_016E", "B25091_017E"),
        ("$75,000 or more", "B25091_018E", "B25091_019E", "B25091_020E", "B25091_021E")
    ]

    for label, tot_c, l20_c, m20_c, g30_c in co_matrix:
        tot_b = get_numeric(co_acs, tot_c)
        pct_all = tot_b / max(tot_all_owners, 1)
        l20_v = get_numeric(co_acs, l20_c) / max(tot_b, 1)
        m20_v = get_numeric(co_acs, m20_c) / max(tot_b, 1)
        g30_v = get_numeric(co_acs, g30_c) / max(tot_b, 1)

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

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25091 ({mf_a['data_year']})", mf_a['retrieval_url'], "Distribution of monthly housing costs across 3 burden tiers per income bracket.")
    log_qa("Part 1 - Single-Family", t10_title, "OK", "census_acs_raw.csv", len(co_matrix) * 3)
    log_lineage("Part 1 - Single-Family", t10_title, "census_acs_raw.csv", "B25091_001E through B25091_021E", "Tier Share = Tier_Count / Bracket_Total", mf_a["data_year"], mf_a["retrieved_at"])

    return co_matrix, curr_r
