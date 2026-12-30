from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_17(ws, curr_r, rent_under_1br, val_under_140k, rent_family, val_family, tot_below_alice, alice_data_year, mf_al):
    # Table 17: Total Cost-Efficient Stock vs. Total ALICE
    t17_title = "Table 17: Total Cost-Efficient Housing Stock vs. Total ALICE Households"
    t17_sub = "Rock County Aggregate Cost-Efficient Housing Balance"
    curr_r = write_table_title(ws, curr_r, t17_title, t17_sub)
    headers_t17 = ["Total Households Below ALICE Threshold", "Total Housing Units with Monthly Costs < 2-BR FMR", "Net Housing Shortage / (Deficit)"]
    curr_r = write_headers(ws, curr_r, headers_t17)

    tot_avail_stock = (rent_under_1br + val_under_140k) + (rent_family + val_family)
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, tot_below_alice, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_avail_stock, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=B{curr_r}-A{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"United For ALICE Wisconsin ({alice_data_year}) & Census ACS", mf_al['retrieval_url'], "Net Shortage = Total Units Below 2-BR FMR - Total Below ALICE Threshold.")
    log_qa("Part 1 - Single-Family", t17_title, "OK", "alice_wisconsin__County.csv", 1)
    log_lineage("Part 1 - Single-Family", t17_title, "alice_wisconsin__County.csv, census_acs_raw.csv", "Households, Poverty, ALICE, B25063_*, B25075_*", "Net Shortage = Total_Affordable_Units - Total_ALICE", alice_data_year, mf_al["retrieved_at"])

    return curr_r
