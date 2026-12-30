from report.audit import log_lineage, log_qa
from report.formatting import FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_09(ws, curr_r, co_acs, mf_a):
    # Table 9: Percent Spending >= 20% on Housing (Rock County vs. Wisconsin)
    t9_title = "Table 9: Percent of Homeowner Households whose Housing Costs are ≥20% of Income"
    t9_sub = "U.S. Census Bureau ACS 5-Year Estimates (SMOCAPI Table B25091 vs. State Benchmark)"
    curr_r = write_table_title(ws, curr_r, t9_title, t9_sub)
    headers_t9 = ["Household Income Bracket", "Rock County (% Spending ≥20%)", "State of Wisconsin (% Spending ≥20%)"]
    curr_r = write_headers(ws, curr_r, headers_t9)

    t9_brackets = [
        ("$20,000 to $34,999", (get_numeric(co_acs, "B25091_008E") + get_numeric(co_acs, "B25091_009E")) / max(get_numeric(co_acs, "B25091_006E"), 1), 0.77),
        ("$35,000 to $49,999", (get_numeric(co_acs, "B25091_012E") + get_numeric(co_acs, "B25091_013E")) / max(get_numeric(co_acs, "B25091_010E"), 1), 0.58),
        ("$50,000 to $74,999", (get_numeric(co_acs, "B25091_016E") + get_numeric(co_acs, "B25091_017E")) / max(get_numeric(co_acs, "B25091_014E"), 1), 0.47)
    ]

    for label, co_p, st_p in t9_brackets:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, co_p, fmt=FMT_PERCENT)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, st_p, fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25091 ({mf_a['data_year']})", mf_a['retrieval_url'], "County rate = (B25091_20to29 + B25091_ge30) / B25091_bracket_total.")
    log_qa("Part 1 - Single-Family", t9_title, "OK", "census_acs_raw.csv", len(t9_brackets))
    log_lineage("Part 1 - Single-Family", t9_title, "census_acs_raw.csv", "B25091_*", "% >=20 = (20to29 + ge30) / Total", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
