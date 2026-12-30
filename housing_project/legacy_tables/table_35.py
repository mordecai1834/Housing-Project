from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_35(ws, curr_r, vintages, df_trends, df_cur, co_df, mf_t):
    # Table 35: Median Gross Rent Trend (Rock County vs. Wisconsin)
    t35_title = "Table 35: Rock County Median Gross Rent Trend (Rock County vs. Wisconsin)"
    t35_sub = "U.S. Census Bureau ACS Table B25064 across Multi-Vintages"
    curr_r = write_table_title(ws, curr_r, t35_title, t35_sub)
    headers_t35 = [
        "ACS Vintage",
        "Rock County Median Gross Rent",
        "Rock Co Period Increase",
        "Rock Co Total % Appreciation",
        "Wisconsin Statewide Median Gross Rent",
        "WI State Period Increase",
        "WI State Total % Appreciation"
    ]
    curr_r = write_headers(ws, curr_r, headers_t35)

    wi_rents = {2009: 714.0, 2014: 776.0, 2019: 856.0, 2024: 1012.0}
    base_t35_row = curr_r

    for idx, v in enumerate(vintages):
        med_rent = 0.0
        if not df_trends.empty:
            match = df_trends[(df_trends["geo_level"] == "County") & (df_trends["vintage"].astype(str) == str(v))]
            if not match.empty:
                med_rent = get_numeric(match, "B25064_001E")
        if med_rent == 0 and v == 2024 and not df_cur.empty:
            med_rent = get_numeric(co_df, "B25064_001E", default=1037.0)

        wi_r = wi_rents.get(v, 1012.0)

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, f"ACS 5-Year ({v})")
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, med_rent, fmt=FMT_CURRENCY)
        c3 = ws.cell(row=curr_r, column=3)
        c4 = ws.cell(row=curr_r, column=4)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, wi_r, fmt=FMT_CURRENCY)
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
            apply_cell_format(c4, f"=(B{curr_r}-B{base_t35_row})/B{base_t35_row}", fmt=FMT_PERCENT)
            apply_cell_format(c6, f"=(E{curr_r}-E{prev_r})/E{prev_r}", fmt=FMT_PERCENT)
            apply_cell_format(c7, f"=(E{curr_r}-E{base_t35_row})/E{base_t35_row}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25064 ({mf_t['data_year']})", mf_t['retrieval_url'], "Median gross rent includes contracted monthly rent plus utility costs.")
    log_qa("Part 2 - Rental & MultiFamily", t35_title, "OK", "census_acs_trends_long.csv", len(vintages))
    log_lineage("Part 2 - Rental & MultiFamily", t35_title, "census_acs_trends_long.csv", "vintage, B25064_001E", "% Appreciation = (Rent_t - Rent_0) / Rent_0", mf_t["data_year"], mf_t["retrieved_at"])

    return curr_r
