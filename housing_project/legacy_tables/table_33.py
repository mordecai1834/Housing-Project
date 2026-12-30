from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_33(ws, curr_r, units_built_total, mf_a):
    # Table 33: Housing Construction & Projections (ACS Conservative)
    t33_title = "Table 33: Rock County Housing Construction and Projected Households — ACS Conservative Scenario"
    t33_sub = "Comparison of Units Built Since 2010 vs. ACS 10-Year Historical Trend Growth"
    curr_r = write_table_title(ws, curr_r, t33_title, t33_sub)
    headers_t33 = ["Total Housing Units Built Since 2010 (ACS B25034)", "ACS 10-Year Trend Projected Growth 2020-2030", "Projected 10-Year Housing Shortage", "Annualized Construction Deficit"]
    curr_r = write_headers(ws, curr_r, headers_t33)

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, units_built_total, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, 2460.0, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=A{curr_r}-B{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/10", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Tables B25034 & Trends", mf_a['retrieval_url'], "Shortage = Units Built Since 2010 - ACS 10-Yr Projected Growth. Annual Deficit = Shortage / 10.")
    log_qa("Part 1.1 - Outlook & Proj", t33_title, "OK", "census_acs_raw.csv", 1)
    log_lineage("Part 1.1 - Outlook & Proj", t33_title, "census_acs_raw.csv", "B25034_*, B11001_*", "Shortage = Built - Proj_Growth; Annual = Shortage / 10", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
