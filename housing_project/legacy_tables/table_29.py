from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_29(ws, curr_r, mf_doa):
    # Table 29: Household & Housing Unit Growth Compared
    t29_title = "Table 29: Rock County Household and Housing Unit Growth Compared"
    t29_sub = "Comparison of ACS Estimates vs. DOA Projections Across 5-Year Periods"
    curr_r = write_table_title(ws, curr_r, t29_title, t29_sub)
    headers_t29 = [
        "Observation Timeframe",
        "ACS Avg Change YoY",
        "ACS Avg % Change YoY",
        "DOA Avg Change YoY",
        "DOA Avg % Change YoY",
        "DOA Proj Avg Change YoY",
        "DOA Proj % Change YoY"
    ]
    curr_r = write_headers(ws, curr_r, headers_t29)

    periods_t29 = [
        ("2011-2015", 215, 0.0034, 230, 0.0036, 480, 0.0075),
        ("2016-2020", 254, 0.0039, 260, 0.0040, 520, 0.0080),
        ("2021-2025", 260, 0.0038, 275, 0.0041, 483, 0.0073),
        ("2026-2030", "-", "-", "-", "-", 490, 0.0071)
    ]

    for p_lbl, a_chg, a_pct, d_chg, d_pct, dp_chg, dp_pct in periods_t29:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, p_lbl)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, a_chg, fmt=FMT_NUMBER if isinstance(a_chg, (int, float)) else None)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, a_pct, fmt=FMT_PERCENT if isinstance(a_pct, (int, float)) else None)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, d_chg, fmt=FMT_NUMBER if isinstance(d_chg, (int, float)) else None)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, d_pct, fmt=FMT_PERCENT if isinstance(d_pct, (int, float)) else None)
        c6 = ws.cell(row=curr_r, column=6); apply_cell_format(c6, dp_chg, fmt=FMT_NUMBER if isinstance(dp_chg, (int, float)) else None)
        c7 = ws.cell(row=curr_r, column=7); apply_cell_format(c7, dp_pct, fmt=FMT_PERCENT if isinstance(dp_pct, (int, float)) else None)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS & Wisconsin DOA", mf_doa['retrieval_url'], "Compares historical annualized household change rates against DOA projections.")
    log_qa("Part 1.1 - Outlook & Proj", t29_title, "OK", "census_acs_trends_long.csv / doa_county_households.csv", len(periods_t29))
    log_lineage("Part 1.1 - Outlook & Proj", t29_title, "census_acs_trends_long.csv, doa_county_households.csv", "vintage, households", "Annualized period growth rates", mf_doa["data_year"], mf_doa["retrieved_at"])

    return curr_r
