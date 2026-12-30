from report.audit import log_lineage
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_m4(m_name, ws, curr_r, muni_acs, counts, raw_bundle, ws_title):
    # Table M4: Household Income Distribution
    t_m4_title = f"Table M4: {m_name} Household Income Distribution (Table B19001)"
    curr_r = write_table_title(ws, curr_r, t_m4_title, f"Median Household Income: ${get_numeric(muni_acs, 'B19013_001E'):,.0f} (MOE ±${get_numeric(muni_acs, 'B19013_001M'):,.0f})")
    headers_m4 = ["Household Income Tier", "Number of Households", "Margin of Error (MOE ±)", "% of Total Households"]
    curr_r = write_headers(ws, curr_r, headers_m4)

    tot_m4_hh = get_numeric(muni_acs, "B19001_001E", default=get_numeric(muni_acs, "B25002_002E"))
    income_brackets = [
        ("Less than $10,000", "B19001_002E", "B19001_002M"),
        ("$10,000 to $14,999", "B19001_003E", "B19001_003M"),
        ("$15,000 to $19,999", "B19001_004E", "B19001_004M"),
        ("$20,000 to $24,999", "B19001_005E", "B19001_005M"),
        ("$25,000 to $29,999", "B19001_006E", "B19001_006M"),
        ("$30,000 to $34,999", "B19001_007E", "B19001_007M"),
        ("$35,000 to $39,999", "B19001_008E", "B19001_008M"),
        ("$40,000 to $44,999", "B19001_009E", "B19001_009M"),
        ("$45,000 to $49,999", "B19001_010E", "B19001_010M"),
        ("$50,000 to $59,999", "B19001_011E", "B19001_011M"),
        ("$60,000 to $74,999", "B19001_012E", "B19001_012M"),
        ("$75,000 to $99,999", "B19001_013E", "B19001_013M"),
        ("$100,000 to $124,999", "B19001_014E", "B19001_014M"),
        ("$125,000 to $149,999", "B19001_015E", "B19001_015M"),
        ("$150,000 to $199,999", "B19001_016E", "B19001_016M"),
        ("$200,000 or more", "B19001_017E", "B19001_017M"),
    ]

    t4_start = curr_r
    for label, e_c, m_c in income_brackets:
        e_v = get_numeric(muni_acs, e_c)
        m_v = get_numeric(muni_acs, m_c)
        is_low = (e_v > 0 and m_v > 0 and (m_v / e_v) > 0.50)
        if is_low: counts["low_rel"] += 1
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, e_v, fmt=FMT_NUMBER, is_low_rel=is_low)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, m_v, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/{tot_m4_hh if tot_m4_hh > 0 else 1}", fmt=FMT_PERCENT)
        curr_r += 1

    t4_end = curr_r - 1
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Households", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, f"=SUM(B{t4_start}:B{t4_end})", fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, get_numeric(muni_acs, "B19001_001M"), fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "=1.0", fmt=FMT_PERCENT, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Tables B19001 & B19013 ({raw_bundle['mf_acs']['data_year']})", raw_bundle['mf_acs']['retrieval_url'], "% of Total = Bracket Households / Total Households (B19001_001E).")
    log_lineage(ws_title, t_m4_title, "census_acs_raw.csv", "B19001_*, B19013_*", "% of Total = B_r / Total_HH", raw_bundle['mf_acs']['data_year'], raw_bundle['mf_acs']['retrieved_at'])

    return curr_r, t4_end, t4_start
