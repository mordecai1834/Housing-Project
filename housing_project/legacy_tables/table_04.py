from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_04(ws, curr_r, df_trends, co_acs, mf_t):
    # Table 4: Rock County Median Home Value Benchmark (ACS B25077)
    t4_title = "Table 4: Rock County Median Home Value Benchmark (ACS Vintages 2009-2024)"
    t4_sub = "U.S. Census Bureau ACS 5-Year Estimates (Table B25077 Median Owner-Estimated Value)"
    curr_r = write_table_title(ws, curr_r, t4_title, t4_sub)
    headers_t4 = ["ACS 5-Year Vintage", "Owner-Estimated Median Value", "Period Dollar Increase", "Period % Appreciation", "Total % Appreciation Since Base (2009)"]
    curr_r = write_headers(ws, curr_r, headers_t4)

    acs_rows = []
    if not df_trends.empty and "B25077_001E" in df_trends.columns:
        co_trends = df_trends[df_trends["geo_level"] == "County"].copy().sort_values("vintage").reset_index(drop=True)
        for _, row_t in co_trends.iterrows():
            acs_rows.append((str(row_t.get("vintage", "")), get_numeric(co_trends, "B25077_001E", _)))
    elif not co_acs.empty and "B25077_001E" in co_acs.columns:
        acs_rows.append(("2024 (Current)", float(co_acs["B25077_001E"].iloc[0])))

    base_t4_row = curr_r
    for idx, (v_yr, val) in enumerate(acs_rows):
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, f"ACS 5-Year ({v_yr})")
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, val, fmt=FMT_CURRENCY)
        c3 = ws.cell(row=curr_r, column=3)
        c4 = ws.cell(row=curr_r, column=4)
        c5 = ws.cell(row=curr_r, column=5)
        if idx == 0:
            apply_cell_format(c3, "-")
            apply_cell_format(c4, "-")
            apply_cell_format(c5, "-")
        else:
            prev_r = curr_r - 1
            apply_cell_format(c3, f"=B{curr_r}-B{prev_r}", fmt=FMT_CURRENCY)
            apply_cell_format(c4, f"=(B{curr_r}-B{prev_r})/B{prev_r}", fmt=FMT_PERCENT)
            apply_cell_format(c5, f"=(B{curr_r}-B{base_t4_row})/B{base_t4_row}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"U.S. Census Bureau ACS Table B25077 ({mf_t['data_year']})",
        f"Census ACS API",
        "ACS median home value is an owner-estimated valuation, NOT a closed sale deed price. Period % = (Value_t - Value_{t-1}) / Value_{t-1}."
    )
    log_qa("Part 1 - Single-Family", t4_title, "OK", "census_acs_trends_long.csv", len(acs_rows))
    log_lineage("Part 1 - Single-Family", t4_title, "census_acs_trends_long.csv", "vintage, B25077_001E", "Dollar Increase = B_r - B_{r-1}; % Total = (B_r - B_base) / B_base", mf_t["data_year"], mf_t["retrieved_at"])

    return curr_r
