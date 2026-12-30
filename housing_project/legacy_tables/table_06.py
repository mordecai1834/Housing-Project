from pipeline_config import COUNTY_NAME
from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_06(ws, curr_r, df_trends, co_acs, mf_t):
    # Table 6: Rock County Historical Home Value Trend (15-Year Benchmark)
    t6_title = "Table 6: Rock County Historical Home Value Long-Term Trend (ACS 15-Year Summary)"
    t6_sub = "Long-Term Value Appreciation Comparison: Base Vintage (2009) vs. Current Vintage (2024)"
    curr_r = write_table_title(ws, curr_r, t6_title, t6_sub)
    headers_t6 = ["Metric Benchmark", "ACS 2009 Base Value", "ACS 2024 Current Value", "15-Year Total Dollar Increase", "15-Year Cumulative Appreciation (%)"]
    curr_r = write_headers(ws, curr_r, headers_t6)

    base_val_09 = 0.0
    if not df_trends.empty:
        m09 = df_trends[(df_trends["geo_level"] == "County") & (df_trends["vintage"].astype(str) == "2009")]
        if not m09.empty:
            base_val_09 = get_numeric(m09, "B25077_001E")
    cur_val_24 = get_numeric(co_acs, "B25077_001E")

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, f"{COUNTY_NAME} County Median Home Value")
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, base_val_09, fmt=FMT_CURRENCY)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, cur_val_24, fmt=FMT_CURRENCY)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}-B{curr_r}", fmt=FMT_CURRENCY, is_bold=True)
    c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=D{curr_r}/B{curr_r}", fmt=FMT_PERCENT, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"U.S. Census Bureau ACS Table B25077 ({mf_t['data_year']})",
        f"Census ACS API",
        "15-Year Total Dollar Increase = Value_2024 - Value_2009. Cumulative Appreciation = (Value_2024 - Value_2009) / Value_2009."
    )
    log_qa("Part 1 - Single-Family", t6_title, "OK", "census_acs_trends_long.csv", 1)
    log_lineage("Part 1 - Single-Family", t6_title, "census_acs_trends_long.csv", "vintage, B25077_001E", "15-Yr Dollar Change = C - B; % Change = D / B", mf_t["data_year"], mf_t["retrieved_at"])

    return curr_r
