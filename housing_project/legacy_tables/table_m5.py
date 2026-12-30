from report.audit import log_lineage
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_m5(m_name, ws, curr_r, muni_acs, raw_bundle, ws_title):
    # Table M5: Gross Rent Distribution
    t_m5_title = f"Table M5: {m_name} Gross Rent of Occupied Units (Table B25063)"
    curr_r = write_table_title(ws, curr_r, t_m5_title, f"Median Gross Rent: ${get_numeric(muni_acs, 'B25064_001E'):,.0f} (MOE ±${get_numeric(muni_acs, 'B25064_001M'):,.0f})")
    headers_m5 = ["Monthly Gross Rent Tier", "Estimate Renting Households", "% of Total Units Paying Rent"]
    curr_r = write_headers(ws, curr_r, headers_m5)

    tot_renters_m5 = get_numeric(muni_acs, "B25003_003E", default=1.0)
    rent_m5_tiers = [
        ("Less than $500", [f"B25063_{str(i).zfill(3)}E" for i in range(3, 10)]),
        ("$500 to $999", [f"B25063_{str(i).zfill(3)}E" for i in range(10, 15)]),
        ("$1,000 to $1,499", [f"B25063_{str(i).zfill(3)}E" for i in range(15, 20)]),
        ("$1,500 to $1,999", [f"B25063_{str(i).zfill(3)}E" for i in range(20, 22)]),
        ("$2,000 or more", [f"B25063_{str(i).zfill(3)}E" for i in range(22, 27)])
    ]

    for label, e_cs in rent_m5_tiers:
        e_sum = sum(get_numeric(muni_acs, c) for c in e_cs)
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, e_sum, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=B{curr_r}/{tot_renters_m5 if tot_renters_m5 > 0 else 1}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Tables B25063 & B25064 ({raw_bundle['mf_acs']['data_year']})", raw_bundle['mf_acs']['retrieval_url'], "Distribution across 5 price brackets per report format.")
    log_lineage(ws_title, t_m5_title, "census_acs_raw.csv", "B25063_*, B25064_*", "% of Total = B_r / Total_Renters", raw_bundle['mf_acs']['data_year'], raw_bundle['mf_acs']['retrieved_at'])

    return curr_r, tot_renters_m5
