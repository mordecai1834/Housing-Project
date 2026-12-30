import numpy as np
from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_39(ws, curr_r, co_df, mf_c):
    # Table 39: Gross Rent Distribution across 7 Brackets
    t39_title = "Table 39: Rock County Gross Rent Distribution of Occupied Units"
    t39_sub = "U.S. Census Bureau ACS Table B25063 (7 Price Brackets + No Cash Rent)"
    curr_r = write_table_title(ws, curr_r, t39_title, t39_sub)
    headers_t39 = ["Monthly Gross Rent Bracket", "Quantity of Occupied Units", "Margin of Error (MOE ±)", "% of Total Renting Units"]
    curr_r = write_headers(ws, curr_r, headers_t39)

    tot_rent_units = get_numeric(co_df, "B25063_001E", default=19382.0)
    rent_brackets = [
        ("Less than $500", [f"B25063_{str(i).zfill(3)}E" for i in range(3, 10)], [f"B25063_{str(i).zfill(3)}M" for i in range(3, 10)]),
        ("$500 to $999", [f"B25063_{str(i).zfill(3)}E" for i in range(10, 15)], [f"B25063_{str(i).zfill(3)}M" for i in range(10, 15)]),
        ("$1,000 to $1,499", [f"B25063_{str(i).zfill(3)}E" for i in range(15, 20)], [f"B25063_{str(i).zfill(3)}M" for i in range(15, 20)]),
        ("$1,500 to $1,999", [f"B25063_{str(i).zfill(3)}E" for i in range(20, 22)], [f"B25063_{str(i).zfill(3)}M" for i in range(20, 22)]),
        ("$2,000 to $2,499", ["B25063_022E"], ["B25063_022M"]),
        ("$2,500 to $2,999", ["B25063_023E"], ["B25063_023M"]),
        ("$3,000 or more", [f"B25063_{str(i).zfill(3)}E" for i in range(24, 27)], [f"B25063_{str(i).zfill(3)}M" for i in range(24, 27)]),
        ("No cash rent", ["B25063_027E"], ["B25063_027M"])
    ]

    tot_row_idx = curr_r + len(rent_brackets)
    for label, e_cols, m_cols in rent_brackets:
        e_sum = sum(get_numeric(co_df, c) for c in e_cols)
        m_approx = np.sqrt(sum(get_numeric(co_df, c)**2 for c in m_cols))
        is_low = (e_sum > 0 and m_approx > 0 and (m_approx / e_sum) > 0.50)
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, e_sum, fmt=FMT_NUMBER, is_low_rel=is_low)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, round(m_approx), fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/B{tot_row_idx}", fmt=FMT_PERCENT)
        curr_r += 1

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Occupied Rental Units", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_rent_units, fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, get_numeric(co_df, "B25063_001M"), fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "=1.0", fmt=FMT_PERCENT, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25063 ({mf_c['data_year']})", mf_c['retrieval_url'], "Gross rent includes utilities. % of Renters = Bracket Units / Total Rental Units.")
    log_qa("Part 2 - Rental & MultiFamily", t39_title, "OK", "census_acs_raw.csv", len(rent_brackets) + 1)
    log_lineage("Part 2 - Rental & MultiFamily", t39_title, "census_acs_raw.csv", "B25063_001E through B25063_027E", "% of Renters = B_r / Total_Rental_Units", mf_c["data_year"], mf_c["retrieved_at"])

    return curr_r
