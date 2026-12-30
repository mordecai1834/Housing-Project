from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_23(ws, curr_r, co_acs, tot_units_21, mf_a):
    # Table 23: Seasonal and Vacant Housing Units
    t23_title = "Table 23: Rock County Homes Used for Seasonal, Recreational, or Occasional Use"
    t23_sub = "U.S. Census Bureau ACS Tables B25002 & B25004"
    curr_r = write_table_title(ws, curr_r, t23_title, t23_sub)
    headers_t23 = ["Housing Vacancy Category", "Estimate Units", "Margin of Error (MOE ±)", "% of Total Housing Units"]
    curr_r = write_headers(ws, curr_r, headers_t23)

    tot_vac = get_numeric(co_acs, "B25002_003E")
    seasonal_vac = get_numeric(co_acs, "B25004_006E")

    vac_items = [
        ("Total Occupied Housing Units", get_numeric(co_acs, "B25002_002E"), get_numeric(co_acs, "B25002_002M")),
        ("Total Vacant Housing Units (All Categories)", tot_vac, get_numeric(co_acs, "B25002_003M")),
        ("Vacant for Seasonal, Recreational, or Occasional Use", seasonal_vac, get_numeric(co_acs, "B25004_006M")),
        ("Other Vacant Housing Units", tot_vac - seasonal_vac, get_numeric(co_acs, "B25004_008M"))
    ]

    for label, e_v, m_v in vac_items:
        is_low = (e_v > 0 and m_v > 0 and (m_v / e_v) > 0.50)
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, e_v, fmt=FMT_NUMBER, is_low_rel=is_low)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, m_v, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/{tot_units_21}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Tables B25002 & B25004 ({mf_a['data_year']})", mf_a['retrieval_url'], "% of Total = Category Units / Total Housing Units.")
    log_qa("Part 1 - Single-Family", t23_title, "OK", "census_acs_raw.csv", len(vac_items))
    log_lineage("Part 1 - Single-Family", t23_title, "census_acs_raw.csv", "B25002_002E, B25002_003E, B25004_006E", "% of Total = B_r / B25002_001E", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
