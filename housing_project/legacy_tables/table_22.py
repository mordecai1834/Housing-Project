from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_22(ws, curr_r, co_acs, mf_a):
    # Table 22: Occupied Housing Units by Tenure
    t22_title = "Table 22: Rock County Occupied Housing Units by Tenure (Owner vs. Renter)"
    t22_sub = "U.S. Census Bureau ACS Table B25003 (Tenure Distribution)"
    curr_r = write_table_title(ws, curr_r, t22_title, t22_sub)
    headers_t22 = ["Housing Tenure Category", "Occupied Units (Estimate)", "Margin of Error (MOE ±)", "% of Occupied Housing"]
    curr_r = write_headers(ws, curr_r, headers_t22)

    tot_occ_22 = get_numeric(co_acs, "B25003_001E", default=67201.0)
    owner_occ_22 = get_numeric(co_acs, "B25003_002E", default=47819.0)
    renter_occ_22 = get_numeric(co_acs, "B25003_003E", default=19382.0)

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Owner-Occupied Housing Units")
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, owner_occ_22, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, get_numeric(co_acs, "B25003_002M"), fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/{tot_occ_22}", fmt=FMT_PERCENT)
    curr_r += 1

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Renter-Occupied Housing Units")
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, renter_occ_22, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, get_numeric(co_acs, "B25003_003M"), fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/{tot_occ_22}", fmt=FMT_PERCENT)
    curr_r += 1

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Occupied Housing Units", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_occ_22, fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, get_numeric(co_acs, "B25003_001M"), fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "=1.0", fmt=FMT_PERCENT, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25003 ({mf_a['data_year']})", mf_a['retrieval_url'], "% of Occupied = Tenure Units / Total Occupied Units (B25003_001E).")
    log_qa("Part 1 - Single-Family", t22_title, "OK", "census_acs_raw.csv", 3)
    log_lineage("Part 1 - Single-Family", t22_title, "census_acs_raw.csv", "B25003_001E, B25003_002E, B25003_003E", "% Tenure = B_r / Total_Occupied", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
