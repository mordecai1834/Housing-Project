import pandas as pd
from report.audit import log_lineage
from report.formatting import FMT_CURRENCY, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_m1(m_name, ws, curr_r, muni_acs, mapped_zip, df_realtor_zip, counts, raw_bundle, ws_title):
    # Table M1: Single-Family Median Price Trend
    t_m1_title = f"Table M1: {m_name} Single-Family Median Price Trend"
    curr_r = write_table_title(ws, curr_r, t_m1_title, "Realtor.com ZIP Median Listing Price vs. Rock County Benchmark")
    headers_m1 = ["Year", f"{m_name} Median Home Price", "Increase from Previous Year", "Total % Appreciation Since Base", "Rock County Median Benchmark"]
    curr_r = write_headers(ws, curr_r, headers_m1)

    med_acs_val = get_numeric(muni_acs, "B25077_001E")

    if mapped_zip and not df_realtor_zip.empty:
        counts["estimated"] += 1
        rz_match = df_realtor_zip[df_realtor_zip["postal_code"].astype(str).str.zfill(5) == mapped_zip.zfill(5)].copy()
        if not rz_match.empty:
            rz_match["year"] = rz_match["month_date_yyyymm"].astype(str).str[:4]
            rz_match["price_num"] = pd.to_numeric(rz_match["median_listing_price"], errors="coerce")
            ann_m1 = rz_match.groupby("year")["price_num"].median().reset_index().sort_values("year")
            
            base_m1_row = curr_r
            for idx, r_row in ann_m1.iterrows():
                yr_val = str(r_row["year"])
                if yr_val == "2026": yr_val += " (Partial)"
                p_val = float(r_row["price_num"])

                c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, yr_val)
                c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, p_val, fmt=FMT_CURRENCY)
                c3 = ws.cell(row=curr_r, column=3)
                c4 = ws.cell(row=curr_r, column=4)
                c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, "$285,000", fmt=FMT_CURRENCY)

                if curr_r == base_m1_row:
                    apply_cell_format(c3, "-")
                    apply_cell_format(c4, "-")
                else:
                    prev_r = curr_r - 1
                    apply_cell_format(c3, f"=(B{curr_r}-B{prev_r})/B{prev_r}", fmt=FMT_PERCENT)
                    apply_cell_format(c4, f"=(B{curr_r}-B{base_m1_row})/B{base_m1_row}", fmt=FMT_PERCENT)
                curr_r += 1
    else:
        counts["missing"] += 1
        counts["substitute"] += 1
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "2024 Benchmark")
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, med_acs_val, fmt=FMT_CURRENCY)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "SUBSTITUTE: ACS B25077", fmt=None)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "No direct ZIP mapping", fmt=None)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, "$231,600", fmt=FMT_CURRENCY)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Realtor.com ZIP Inventory & Census ACS B25077", raw_bundle['mf_realtor']['retrieval_url'], "ZIP code boundaries do not align with municipal borders; figures are estimates. Unmapped towns display ACS owner-estimated median value.")
    log_lineage(ws_title, t_m1_title, "realtor_zip.csv, census_acs_raw.csv", "postal_code, median_listing_price, B25077_001E", "YoY % = (P_t - P_{t-1})/P_{t-1}", raw_bundle['mf_realtor']['data_year'], raw_bundle['mf_realtor']['retrieved_at'])

    return curr_r
