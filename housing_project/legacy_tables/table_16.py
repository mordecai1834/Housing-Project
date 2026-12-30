from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_16(ws, curr_r, fmr_1br, single_under_65, single_ge_65, rent_under_1br, val_under_140k, fmr_2br, fam_alice_hh, rent_family, val_family, mf_h):
    # Table 16: Cost-Efficient Units & ALICE Households Summary
    t16_title = "Table 16: Cost-Efficient Housing Units & ALICE Households Summary Comparison"
    t16_sub = "Summary of Sub-Target Household Groups vs. Dedicated Affordable Stock"
    curr_r = write_table_title(ws, curr_r, t16_title, t16_sub)
    headers_t16 = ["Household Cohort Target", "HUD FMR Monthly Cost Allocation", "Households Below ALICE", "Affordable Housing Units", "Net Deficit / (Surplus)"]
    curr_r = write_headers(ws, curr_r, headers_t16)

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Single or Cohabiting Households")
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, fmr_1br, fmt=FMT_CURRENCY)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, single_under_65 + single_ge_65, fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, rent_under_1br + val_under_140k, fmt=FMT_NUMBER)
    c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=D{curr_r}-C{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Families with Children")
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, fmr_2br, fmt=FMT_CURRENCY)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, fam_alice_hh, fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, rent_family + val_family, fmt=FMT_NUMBER)
    c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=D{curr_r}-C{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"United For ALICE & HUD FMR ({mf_h['data_year']})", mf_h['retrieval_url'], "Deficit = Affordable Units - Households Below ALICE.")
    log_qa("Part 1 - Single-Family", t16_title, "OK", "Summary", 2)
    log_lineage("Part 1 - Single-Family", t16_title, "hud_fmr_raw.csv, alice_wisconsin__County.csv", "one_bedroom, two_bedroom, ALICE Households", "Net = Units - Target_Households", mf_h["data_year"], mf_h["retrieved_at"])

    return curr_r
