from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_38(ws, curr_r, co_df, mf_c):
    # Table 38: Renter Households Spending >30% & >20% by Income Bracket
    t38_title = "Table 38: Rock County Renter-Occupied Household Spending on Housing by Income Bracket"
    t38_sub = "U.S. Census Bureau ACS Table B25074 (Gross Rent by Household Income)"
    curr_r = write_table_title(ws, curr_r, t38_title, t38_sub)
    headers_t38 = ["Yearly Income Bracket", "Total Rent-Occupied Households", "Households Spending >30% of Income on Rent", "Households Spending >20% of Income on Rent"]
    curr_r = write_headers(ws, curr_r, headers_t38)

    renter_matrix = [
        ("Less than $20,000", "B25074_002E", "B25074_004E", "B25074_005E"),
        ("$20,000 to $34,999", "B25074_009E", "B25074_011E", "B25074_012E"),
        ("$35,000 to $49,999", "B25074_016E", "B25074_018E", "B25074_019E"),
        ("$50,000 to $74,999", "B25074_023E", "B25074_025E", "B25074_026E"),
        ("$75,000 or more", "B25074_030E", "B25074_032E", "B25074_033E")
    ]

    t38_start = curr_r
    for label, tot_c, m20_c, g30_c in renter_matrix:
        tot_v = get_numeric(co_df, tot_c)
        g30_v = get_numeric(co_df, g30_c)
        ge20_v = get_numeric(co_df, m20_c) + g30_v

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_v, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, g30_v, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, ge20_v, fmt=FMT_NUMBER)
        curr_r += 1

    t38_end = curr_r - 1
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, f"=SUM(B{t38_start}:B{t38_end})", fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=SUM(C{t38_start}:C{t38_end})", fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=SUM(D{t38_start}:D{t38_end})", fmt=FMT_NUMBER, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25074 ({mf_c['data_year']})", mf_c['retrieval_url'], "Tabulates renter households spending >30% and >20% across 5 standard income tiers.")
    log_qa("Part 2 - Rental & MultiFamily", t38_title, "OK", "census_acs_raw.csv", len(renter_matrix) + 1)
    log_lineage("Part 2 - Rental & MultiFamily", t38_title, "census_acs_raw.csv", "B25074_*", "Total = SUM(B_start:B_end)", mf_c["data_year"], mf_c["retrieved_at"])

    return curr_r
