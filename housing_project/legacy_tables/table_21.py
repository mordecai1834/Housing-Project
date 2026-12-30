from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_21(ws, curr_r, co_acs, mf_a):
    # Table 21: Percentage of Housing by Structure Type
    t21_title = "Table 21: Rock County Percentage of Housing by Structure Type"
    t21_sub = "U.S. Census Bureau ACS Table B25024 (Units in Structure)"
    curr_r = write_table_title(ws, curr_r, t21_title, t21_sub)
    headers_t21 = ["Type of Housing Structure", "Quantity of Units (Estimate)", "Margin of Error (MOE ±)", "% of Total Housing Stock"]
    curr_r = write_headers(ws, curr_r, headers_t21)

    tot_units_21 = get_numeric(co_acs, "B25024_001E", default=71109.0)
    structure_types = [
        ("Single-Family: 1-Unit, Detached", "B25024_002E", "B25024_002M"),
        ("Single-Family: 1-Unit, Attached", "B25024_003E", "B25024_003M"),
        ("Multi-Family: 2 Units", "B25024_004E", "B25024_004M"),
        ("Multi-Family: 3 or 4 Units", "B25024_005E", "B25024_005M"),
        ("Multi-Family: 5 or More Units", "B25024_006E", "B25024_006M"),
        ("Mobile Home / Manufactured Housing", "B25024_010E", "B25024_010M")
    ]

    for label, e_col, m_col in structure_types:
        e_val = get_numeric(co_acs, e_col)
        m_val = get_numeric(co_acs, m_col)
        is_low = (e_val > 0 and m_val > 0 and (m_val / e_val) > 0.50)
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, e_val, fmt=FMT_NUMBER, is_low_rel=is_low)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, m_val, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/{tot_units_21}", fmt=FMT_PERCENT)
        curr_r += 1

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Housing Units", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_units_21, fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, get_numeric(co_acs, "B25024_001M"), fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "=1.0", fmt=FMT_PERCENT, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25024 ({mf_a['data_year']})", mf_a['retrieval_url'], "% of Total = Category Units / Total Housing Units (B25024_001E).")
    log_qa("Part 1 - Single-Family", t21_title, "OK", "census_acs_raw.csv", len(structure_types) + 1)
    log_lineage("Part 1 - Single-Family", t21_title, "census_acs_raw.csv", "B25024_*", "% of Total = B / Total_Units", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r, tot_units_21
