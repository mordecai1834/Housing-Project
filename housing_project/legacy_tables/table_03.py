import pandas as pd
from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_03(ws, curr_r, df_realtor, mf_r):
    # Table 3: Rock County Median Home Price Trend (Realtor.com)
    t3_title = "Table 3: Rock County Median Home Price Trend (Realtor.com 2016-2026)"
    t3_sub = "Realtor.com Core Listing Metrics Historical Median Listing Price"
    curr_r = write_table_title(ws, curr_r, t3_title, t3_sub)
    headers_t3 = ["Year", "Median For-Sale Listing Price", "Yearly Increase", "Total % Appreciation Since 2016"]
    curr_r = write_headers(ws, curr_r, headers_t3)

    df_realtor["median_listing_price_num"] = pd.to_numeric(df_realtor["median_listing_price"], errors="coerce")
    ann_realtor = df_realtor.groupby("year")["median_listing_price_num"].median().reset_index().sort_values("year")

    base_t3_row = curr_r
    for idx, row_ann in ann_realtor.iterrows():
        yr_str = str(row_ann["year"])
        if yr_str == "2026":
            yr_str += " (Partial through Nov)"
        val = float(row_ann["median_listing_price_num"])

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, yr_str)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, val, fmt=FMT_CURRENCY)
        c3 = ws.cell(row=curr_r, column=3)
        c4 = ws.cell(row=curr_r, column=4)
        if curr_r == base_t3_row:
            apply_cell_format(c3, "-")
            apply_cell_format(c4, "-")
        else:
            prev_r = curr_r - 1
            apply_cell_format(c3, f"=(B{curr_r}-B{prev_r})/B{prev_r}", fmt=FMT_PERCENT)
            apply_cell_format(c4, f"=(B{curr_r}-B{base_t3_row})/B{base_t3_row}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"Realtor.com Core Listing Metrics ({mf_r['data_year']})",
        f"{mf_r['retrieval_url']}",
        "Realtor.com active asking prices substitute for DOR closed sale records. Yearly Increase = (Price_t - Price_{t-1}) / Price_{t-1}. Total % Appreciation = (Price_t - Price_0) / Price_0."
    )
    log_qa("Part 1 - Single-Family", t3_title, "OK", "realtor_county.csv", len(ann_realtor))
    log_lineage("Part 1 - Single-Family", t3_title, "realtor_county.csv", "month_date_yyyymm, median_listing_price", "YoY % = (P_t - P_{t-1})/P_{t-1}; Total % = (P_t - P_0)/P_0", mf_r["data_year"], mf_r["retrieved_at"])

    return curr_r
