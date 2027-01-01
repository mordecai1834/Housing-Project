from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_27(ws, curr_r, df_trends, df_doa_co, mf_doa):
    # Table 27: County Household Growth County Household and Housing Units (5-Year ACS)
    t27_title = "Table 27: Rock County Household Growth 2010-2020 (Decadal Growth Summary)"
    curr_r = write_table_title(ws, curr_r, t27_title)
    headers_t27 = ["Housing Units Built Since 2010", "Household Growth Since 2010", "Housing Unit Shortage"]
    curr_r = write_headers(ws, curr_r, headers_t27)

    built_2020_plus = 0.0
    built_2010_2019 = 0.0
    units_built_since_2010 = built_2010_2019 + built_2020_plus
    house_hold_growth_since_2010 = 0.0
    if not df_trends.empty:
        co_acs = df_trends[(df_trends["geo_level"] == "County")]
        if not co_acs.empty:
            built_2010_2019 = get_numeric(co_acs, "B25034_003E")
            built_2020_plus = get_numeric(co_acs, "B25034_002E")
    if not df_trends.empty:
        if not co_acs.empty:
            house_hold_growth_since_2010 = get_numeric(co_acs, "")


    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, fmt=FMT_NUMBER)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Wisconsin DOA & U.S. Census Bureau", mf_doa['retrieval_url'], "Household Growth 2010-2020 = Households_2020 - Households_2010.")
    log_qa("Part 1.1 - Outlook & Proj", t27_title, "OK", "doa_county_households.csv", 1)
    log_lineage("Part 1.1 - Outlook & Proj", t27_title, "doa_county_households.csv", "year, households", "Growth = HH_2020 - HH_2010", mf_doa["data_year"], mf_doa["retrieved_at"])

    return curr_r
