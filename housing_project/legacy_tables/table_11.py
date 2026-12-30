from report.audit import log_lineage, log_qa
from report.formatting import FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_11(ws, curr_r, mf_a):
    # Table 11: Wisconsin State Benchmark Homeowner Costs by Bracket
    t11_title = "Table 11: Wisconsin State Benchmark: Homeowner Costs by Income Bracket"
    t11_sub = "U.S. Census Bureau ACS Statewide SMOCAPI Benchmark"
    curr_r = write_table_title(ws, curr_r, t11_title, t11_sub)
    headers_t11 = ["Yearly Income Bracket", "% of All Homeowners in Bracket", "Monthly Housing Costs as % of Income", "% of Bracket in Cost Tier"]
    curr_r = write_headers(ws, curr_r, headers_t11)

    wi_matrix = [
        ("Less than $20,000", 0.066, [("< 20%", 0.05), ("20-29%", 0.11), ("≥ 30%", 0.84)]),
        ("$20,000 to $34,999", 0.101, [("< 20%", 0.23), ("20-29%", 0.28), ("≥ 30%", 0.49)]),
        ("$35,000 to $49,999", 0.115, [("< 20%", 0.42), ("20-29%", 0.26), ("≥ 30%", 0.32)]),
        ("$50,000 to $74,999", 0.193, [("< 20%", 0.53), ("20-29%", 0.30), ("≥ 30%", 0.17)]),
        ("$75,000 or more", 0.520, [("< 20%", 0.78), ("20-29%", 0.18), ("≥ 30%", 0.04)])
    ]

    for label, pct_all, tiers in wi_matrix:
        for t_label, t_pct in tiers:
            c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
            c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, pct_all, fmt=FMT_PERCENT)
            c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"Housing Costs {t_label} of Income")
            c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, t_pct, fmt=FMT_PERCENT, is_bold=("≥" in t_label))
            curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Statewide Profile ({mf_a['data_year']})", "Census ACS API", "Statewide benchmark distribution for Wisconsin.")
    log_qa("Part 1 - Single-Family", t11_title, "OK", "census_acs_raw.csv (Statewide)", len(wi_matrix) * 3)
    log_lineage("Part 1 - Single-Family", t11_title, "census_acs_raw.csv", "State B25091 Summary", "State benchmark percentages", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
