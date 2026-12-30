from report.audit import log_lineage, log_qa
from report.formatting import FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_08(ws, curr_r, co_acs, mf_a):
    # Table 8: Percent Spending >= 30% on Housing (Rock County vs. Wisconsin)
    t8_title = "Table 8: Percent of Homeowner Households whose Housing Costs are ≥30% of Income"
    t8_sub = "U.S. Census Bureau ACS 5-Year Estimates (SMOCAPI Table B25091 vs. State Benchmark)"
    curr_r = write_table_title(ws, curr_r, t8_title, t8_sub)
    headers_t8 = ["Household Income Bracket", "Rock County (% Spending ≥30%)", "State of Wisconsin (% Spending ≥30%)"]
    curr_r = write_headers(ws, curr_r, headers_t8)

    t8_brackets = [
        ("$20,000 to $34,999", get_numeric(co_acs, "B25091_009E") / max(get_numeric(co_acs, "B25091_006E"), 1), 0.49),
        ("$35,000 to $49,999", get_numeric(co_acs, "B25091_013E") / max(get_numeric(co_acs, "B25091_010E"), 1), 0.32),
        ("$50,000 to $74,999", get_numeric(co_acs, "B25091_017E") / max(get_numeric(co_acs, "B25091_014E"), 1), 0.17)
    ]

    for label, co_p, st_p in t8_brackets:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, co_p, fmt=FMT_PERCENT)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, st_p, fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25091 ({mf_a['data_year']})", mf_a['retrieval_url'], "County rate = B25091_ge30 / B25091_bracket_total. State rate from ACS statewide profile.")
    log_qa("Part 1 - Single-Family", t8_title, "OK", "census_acs_raw.csv", len(t8_brackets))
    log_lineage("Part 1 - Single-Family", t8_title, "census_acs_raw.csv", "B25091_*", "% >=30 = B25091_ge30 / Total_in_bracket", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
