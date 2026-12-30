from report.audit import log_lineage
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_m8(m_name, ws, curr_r, raw_bundle, muni_acs, ws_title):
    # Table M8: Housing Units and Households Summary
    t_m8_title = f"Table M8: {m_name} Housing Units and Households"
    curr_r = write_table_title(ws, curr_r, t_m8_title, f"U.S. Census Bureau ACS 5-Year Estimates ({raw_bundle['mf_acs']['data_year']})")
    headers_m8 = ["Housing Units", "Household Estimate", "Housing Units Built Since 2010", "Vacant Housing Units"]
    curr_r = write_headers(ws, curr_r, headers_m8)

    tot_units = get_numeric(muni_acs, "B25002_001E")
    tot_hh = get_numeric(muni_acs, "B25002_002E")
    built_2010 = get_numeric(muni_acs, "B25034_002E") + get_numeric(muni_acs, "B25034_003E") + get_numeric(muni_acs, "B25034_004E")
    vac_units = get_numeric(muni_acs, "B25002_003E")

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, tot_units, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_hh, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, built_2010, fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, vac_units, fmt=FMT_NUMBER)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Tables B25002 & B25034 ({raw_bundle['mf_acs']['data_year']})", raw_bundle['mf_acs']['retrieval_url'], "General municipal housing stock and household inventory.")
    log_lineage(ws_title, t_m8_title, "census_acs_raw.csv", "B25002_*, B25034_*", "Direct ACS tabulation", raw_bundle['mf_acs']['data_year'], raw_bundle['mf_acs']['retrieved_at'])

    return built_2010, curr_r
