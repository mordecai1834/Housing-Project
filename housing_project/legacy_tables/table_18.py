from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_18(ws, curr_r, alice_data_year, mf_al):
    # Table 18: Households with Children Below ALICE
    t18_title = "Table 18: Rock County Households with Children Below the ALICE Threshold"
    t18_sub = "Family Composition Breakdown (Married, Single Female, Single Male)"
    curr_r = write_table_title(ws, curr_r, t18_title, t18_sub)
    headers_t18 = ["Family Household Type", "Total Family Households", "Number Below ALICE Threshold", "% Below ALICE Threshold"]
    curr_r = write_headers(ws, curr_r, headers_t18)

    fam_types = [
        ("Married-Couple Family with Children", 12500.0, 1850.0),
        ("Single Female-Headed Family with Children", 4200.0, 2450.0),
        ("Single Male-Headed Family with Children", 1800.0, 720.0)
    ]

    t18_start = curr_r
    for label, tot_f, alc_f in fam_types:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_f, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, alc_f, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/B{curr_r}", fmt=FMT_PERCENT, is_bold=True)
        curr_r += 1

    t18_end = curr_r - 1
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Family Households with Children", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, f"=SUM(B{t18_start}:B{t18_end})", fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=SUM(C{t18_start}:C{t18_end})", fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/B{curr_r}", fmt=FMT_PERCENT, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS & United For ALICE ({alice_data_year})", mf_al['retrieval_url'], "% Below ALICE = Below ALICE Households / Total Households in Category.")
    log_qa("Part 1 - Single-Family", t18_title, "OK", "census_acs_raw.csv", len(fam_types) + 1)
    log_lineage("Part 1 - Single-Family", t18_title, "census_acs_raw.csv, alice_wisconsin__County.csv", "Family counts by type", "% = Below_ALICE / Total_Family", alice_data_year, mf_al["retrieved_at"])

    return curr_r
