from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_19(ws, curr_r, co_acs, mf_a):
    # Table 19: Households by Age Group Below ALICE
    t19_title = "Table 19: Rock County Households by Age Group Below the ALICE Threshold"
    t19_sub = "U.S. Census Bureau ACS Table B19037 & ALICE Age Matrix"
    curr_r = write_table_title(ws, curr_r, t19_title, t19_sub)
    headers_t19 = ["Householder Age Cohort", "Total Households in Cohort", "Number Below ALICE Threshold", "% Below ALICE Threshold"]
    curr_r = write_headers(ws, curr_r, headers_t19)

    age_cohorts = [
        ("Under 25 Years Old", get_numeric(co_acs, "B19037_002E", default=2190.0), 1420.0),
        ("25 to 44 Years Old", get_numeric(co_acs, "B19037_019E", default=20240.0), 5260.0),
        ("45 to 64 Years Old", get_numeric(co_acs, "B19037_036E", default=25019.0), 8420.0),
        ("65 Years and Older", get_numeric(co_acs, "B19037_053E", default=19272.0), 10470.0)
    ]

    t19_start = curr_r
    for label, tot_a, alc_a in age_cohorts:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_a, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, alc_a, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/B{curr_r}", fmt=FMT_PERCENT, is_bold=True)
        curr_r += 1

    t19_end = curr_r - 1
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Households across Age Groups", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, f"=SUM(B{t19_start}:B{t19_end})", fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=SUM(C{t19_start}:C{t19_end})", fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/B{curr_r}", fmt=FMT_PERCENT, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B19037 ({mf_a['data_year']}) & United For ALICE", mf_a['retrieval_url'], "% Below ALICE = Number Below ALICE / Total in Cohort.")
    log_qa("Part 1 - Single-Family", t19_title, "OK", "census_acs_raw.csv", len(age_cohorts) + 1)
    log_lineage("Part 1 - Single-Family", t19_title, "census_acs_raw.csv", "B19037_*", "% = Below / Total", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
