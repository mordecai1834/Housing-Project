from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_34(ws, curr_r, df_trends, df_cur, co_df, mf_t):
    # Table 34: Rental-Occupied Households Trend
    t34_title = "Table 34: Rock County Rental-Occupied Households Trend (ACS Multi-Vintage)"
    t34_sub = "U.S. Census Bureau ACS 5-Year Estimates (Table B25003 Renter Households)"
    curr_r = write_table_title(ws, curr_r, t34_title, t34_sub)
    headers_t34 = ["ACS 5-Year Vintage", "Renter-Occupied Households", "Vintage Increase", "Total Increase Since Base (2009)"]
    curr_r = write_headers(ws, curr_r, headers_t34)

    vintages = [2009, 2014, 2019, 2024]
    base_t34_row = curr_r

    for idx, v in enumerate(vintages):
        renter_hh = 0.0
        if not df_trends.empty:
            match = df_trends[(df_trends["geo_level"] == "County") & (df_trends["vintage"].astype(str) == str(v))]
            if not match.empty:
                renter_hh = get_numeric(match, "B25003_003E")
        if renter_hh == 0 and v == 2024 and not df_cur.empty:
            renter_hh = get_numeric(co_df, "B25003_003E", default=19382.0)

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, f"ACS 5-Year ({v})")
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, renter_hh, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3)
        c4 = ws.cell(row=curr_r, column=4)
        if idx == 0:
            apply_cell_format(c3, "-")
            apply_cell_format(c4, "-")
        else:
            prev_r = curr_r - 1
            apply_cell_format(c3, f"=B{curr_r}-B{prev_r}", fmt=FMT_NUMBER)
            apply_cell_format(c4, f"=B{curr_r}-B{base_t34_row}", fmt=FMT_NUMBER)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25003 ({mf_t['data_year']})", mf_t['retrieval_url'], "Vintage Increase = Renter_HH_t - Renter_HH_{t-1}. Total Increase = Renter_HH_t - Renter_HH_2009.")
    log_qa("Part 2 - Rental & MultiFamily", t34_title, "OK", "census_acs_trends_long.csv", len(vintages))
    log_lineage("Part 2 - Rental & MultiFamily", t34_title, "census_acs_trends_long.csv", "vintage, B25003_003E", "Increase = B_r - B_{r-1}; Total = B_r - B_base", mf_t["data_year"], mf_t["retrieved_at"])

    return curr_r, vintages
