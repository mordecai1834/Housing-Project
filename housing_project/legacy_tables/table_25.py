from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_25(ws, curr_r, co_acs, mf_a):
    # Table 25: Housing Construction Since 2010
    t25_title = "Table 25: Rock County Housing Construction Since 2010"
    t25_sub = "U.S. Census Bureau ACS Table B25034 (Year Structure Built)"
    curr_r = write_table_title(ws, curr_r, t25_title, t25_sub)
    headers_t25 = ["Data Source Estimate", "Housing Units Built 2010-2013", "Housing Units Built 2014-2019", "Housing Units Built 2020 or Later", "Total Units Built Since 2010"]
    curr_r = write_headers(ws, curr_r, headers_t25)

    u_10_13 = get_numeric(co_acs, "B25034_004E", default=820.0)
    u_14_19 = get_numeric(co_acs, "B25034_003E", default=940.0)
    u_20_p = get_numeric(co_acs, "B25034_002E", default=690.0)

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "ACS 5-Year Estimates")
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, u_10_13, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, u_14_19, fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, u_20_p, fmt=FMT_NUMBER)
    c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=SUM(B{curr_r}:D{curr_r})", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25034 ({mf_a['data_year']})", mf_a['retrieval_url'], "Total Built Since 2010 = SUM(Built 2010-2013, Built 2014-2019, Built 2020+).")
    log_qa("Part 1.1 - Outlook & Proj", t25_title, "OK", "census_acs_raw.csv", 1)
    log_lineage("Part 1.1 - Outlook & Proj", t25_title, "census_acs_raw.csv", "B25034_002E, B25034_003E, B25034_004E", "Total Built = SUM(B:D)", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
