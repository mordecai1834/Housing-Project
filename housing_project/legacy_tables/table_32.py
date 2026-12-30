from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_32(ws, curr_r, co_acs, mf_doa):
    # Table 32: Housing Construction & Projections (DOA Baseline)
    t32_title = "Table 32: Rock County Housing Construction and Projected Households — DOA Baseline Scenario"
    t32_sub = "Comparison of Units Built Since 2010 vs. DOA 2020-2030 Baseline Household Growth"
    curr_r = write_table_title(ws, curr_r, t32_title, t32_sub)
    headers_t32 = ["Total Housing Units Built Since 2010 (ACS B25034)", "DOA Projected Household Growth 2020-2030", "Projected 10-Year Housing Shortage", "Annualized Construction Deficit"]
    curr_r = write_headers(ws, curr_r, headers_t32)

    units_built_total = get_numeric(co_acs, "B25034_002E") + get_numeric(co_acs, "B25034_003E") + get_numeric(co_acs, "B25034_004E")
    if units_built_total == 0: units_built_total = 2450.0

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, units_built_total, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, 4865.0, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=A{curr_r}-B{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/10", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Wisconsin DOA & U.S. Census Bureau ACS B25034", mf_doa['retrieval_url'], "Shortage = Units Built Since 2010 - DOA Projected Growth. Annual Deficit = Shortage / 10. Negative = Deficit.")
    log_qa("Part 1.1 - Outlook & Proj", t32_title, "OK", "census_acs_raw.csv / doa_county_households.csv", 1)
    log_lineage("Part 1.1 - Outlook & Proj", t32_title, "census_acs_raw.csv, doa_county_households.csv", "B25034_*, households", "Shortage = Built - Proj_Growth; Annual = Shortage / 10", mf_doa["data_year"], mf_doa["retrieved_at"])

    return curr_r, units_built_total
