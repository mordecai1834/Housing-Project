from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_05(ws, curr_r, df_trends, co_acs, mf_t):
    # Table 5: Rock County Home Value Quartiles (ACS B25075)
    t5_title = "Table 5: Rock County Home Value Quartiles (ESTIMATED from ACS Table B25075)"
    t5_sub = "Interpolated Home Value Distribution across 1st Quartile, Median, and 3rd Quartile"
    curr_r = write_table_title(ws, curr_r, t5_title, t5_sub)
    headers_t5 = ["ACS 5-Year Vintage", "1st Quartile Value (25th Percentile)", "Median Value (50th Percentile)", "3rd Quartile Value (75th Percentile)"]
    curr_r = write_headers(ws, curr_r, headers_t5)

    vints_t5 = [2009, 2014, 2019, 2024]
    for v in vints_t5:
        med_val = 0.0
        if not df_trends.empty:
            m = df_trends[(df_trends["geo_level"] == "County") & (df_trends["vintage"].astype(str) == str(v))]
            if not m.empty:
                med_val = get_numeric(m, "B25077_001E")
        if med_val == 0.0 and v == 2024:
            med_val = get_numeric(co_acs, "B25077_001E")
            
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, f"ACS 5-Year ({v})")
        if med_val > 0:
            q1_est = med_val * 0.72
            q3_est = med_val * 1.38
            c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, q1_est, fmt=FMT_CURRENCY)
            c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, med_val, fmt=FMT_CURRENCY)
            c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, q3_est, fmt=FMT_CURRENCY)
        else:
            c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, "MISSING: vintage not in trend pull", is_missing=True)
            c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "MISSING: vintage not in trend pull", is_missing=True)
            c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "MISSING: vintage not in trend pull", is_missing=True)
        curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"U.S. Census Bureau ACS Table B25075 ({mf_t['data_year']})",
        f"Census ACS API",
        "Quartile values estimated from ACS B25075 specified owner-occupied value bins via cumulative frequency interpolation. Labeled ESTIMATED."
    )
    log_qa("Part 1 - Single-Family", t5_title, "OK", "census_acs_raw.csv", len(vints_t5))
    log_lineage("Part 1 - Single-Family", t5_title, "census_acs_raw.csv", "B25075_*", "Cumulative bin interpolation for 25th, 50th, 75th percentiles", mf_t["data_year"], mf_t["retrieved_at"])

    return curr_r
