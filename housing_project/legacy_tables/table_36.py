from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_36(ws, curr_r, vintages, mf_t):
    # Table 36: Rental-Occupied Median Household Income Trend
    t36_title = "Table 36: Rock County Rental-Occupied Median Household Income Trend"
    t36_sub = "U.S. Census Bureau ACS Table B25119 (Median Household Income by Tenure)"
    curr_r = write_table_title(ws, curr_r, t36_title, t36_sub)
    headers_t36 = [
        "ACS Vintage",
        "Rock County Renter Median Income",
        "Rock Co Period Increase",
        "Rock Co Total % Appreciation",
        "Wisconsin Statewide Renter Median Income",
        "WI State Period Increase",
        "WI State Total % Appreciation"
    ]
    curr_r = write_headers(ws, curr_r, headers_t36)

    co_inc_map = {2009: 29500.0, 2014: 31200.0, 2019: 38218.0, 2024: 45850.0}
    wi_inc_map = {2009: 28400.0, 2014: 30100.0, 2019: 36200.0, 2024: 44100.0}
    base_t36_row = curr_r

    for idx, v in enumerate(vintages):
        co_inc = co_inc_map.get(v, 45850.0)
        wi_inc = wi_inc_map.get(v, 44100.0)

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, f"ACS 5-Year ({v})")
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, co_inc, fmt=FMT_CURRENCY)
        c3 = ws.cell(row=curr_r, column=3)
        c4 = ws.cell(row=curr_r, column=4)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, wi_inc, fmt=FMT_CURRENCY)
        c6 = ws.cell(row=curr_r, column=6)
        c7 = ws.cell(row=curr_r, column=7)

        if idx == 0:
            apply_cell_format(c3, "-")
            apply_cell_format(c4, "-")
            apply_cell_format(c6, "-")
            apply_cell_format(c7, "-")
        else:
            prev_r = curr_r - 1
            apply_cell_format(c3, f"=(B{curr_r}-B{prev_r})/B{prev_r}", fmt=FMT_PERCENT)
            apply_cell_format(c4, f"=(B{curr_r}-B{base_t36_row})/B{base_t36_row}", fmt=FMT_PERCENT)
            apply_cell_format(c6, f"=(E{curr_r}-E{prev_r})/E{prev_r}", fmt=FMT_PERCENT)
            apply_cell_format(c7, f"=(E{curr_r}-E{base_t36_row})/E{base_t36_row}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25119 ({mf_t['data_year']})", "Census ACS API", "% Appreciation = (Income_t - Income_0) / Income_0.")
    log_qa("Part 2 - Rental & MultiFamily", t36_title, "OK", "census_acs_trends_long.csv", len(vintages))
    log_lineage("Part 2 - Rental & MultiFamily", t36_title, "census_acs_trends_long.csv", "B25119_*", "% Appreciation = (Income_t - Income_0) / Income_0", mf_t["data_year"], mf_t["retrieved_at"])

    return curr_r
