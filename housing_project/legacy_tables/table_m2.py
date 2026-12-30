import pandas as pd
from report.audit import log_lineage
from report.formatting import FMT_DECIMAL, FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_m2(m_name, ws, curr_r, mapped_zip, df_realtor_zip, counts, raw_bundle, ws_title):
    # Table M2: Months' Inventory of Single-Family Homes
    t_m2_title = f"Table M2: {m_name} Months' Inventory: Single-Family Homes"
    curr_r = write_table_title(ws, curr_r, t_m2_title, "Realtor.com Monthly Listing Inventory & Absorption Rate")
    headers_m2 = ["Year", "Homes Sold Proxy", "Months in Period", "Average Sold Per Month", "Average Active Listings", "Months' Supply of Housing", "Absorption Rate"]
    curr_r = write_headers(ws, curr_r, headers_m2)

    if mapped_zip and not df_realtor_zip.empty:
        counts["estimated"] += 1
        rz_match = df_realtor_zip[df_realtor_zip["postal_code"].astype(str).str.zfill(5) == mapped_zip.zfill(5)].copy()
        if not rz_match.empty:
            rz_match["year"] = rz_match["month_date_yyyymm"].astype(str).str[:4]
            rz_match["act_num"] = pd.to_numeric(rz_match["active_listing_count"], errors="coerce")
            rz_match["pend_num"] = pd.to_numeric(rz_match["pending_listing_count"], errors="coerce")
            ann_m2 = rz_match.groupby("year").agg({"act_num": "mean", "pend_num": ["sum", "count", "mean"]}).reset_index()
            ann_m2.columns = ["year", "act_avg", "pend_sum", "mo_cnt", "pend_avg"]
            ann_m2 = ann_m2.sort_values("year")

            for _, r2_row in ann_m2.iterrows():
                yr_val = str(r2_row["year"])
                if yr_val == "2026": yr_val += " (Partial)"
                p_sum = float(r2_row["pend_sum"])
                m_cnt = int(r2_row["mo_cnt"])
                act_v = float(r2_row["act_avg"])

                c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, yr_val)
                c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, p_sum, fmt=FMT_NUMBER)
                c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, m_cnt, fmt=FMT_NUMBER)
                c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/C{curr_r}", fmt=FMT_NUMBER)
                c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, act_v, fmt=FMT_NUMBER)
                c6 = ws.cell(row=curr_r, column=6); apply_cell_format(c6, f"=E{curr_r}/D{curr_r}", fmt=FMT_DECIMAL)
                c7 = ws.cell(row=curr_r, column=7); apply_cell_format(c7, f"=1/F{curr_r}", fmt=FMT_PERCENT)
                curr_r += 1
    else:
        counts["missing"] += 1
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "2026")
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, "MISSING: no direct ZIP mapping", is_missing=True)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "MISSING: no direct ZIP mapping", is_missing=True)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "MISSING: no direct ZIP mapping", is_missing=True)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, "MISSING: no direct ZIP mapping", is_missing=True)
        c6 = ws.cell(row=curr_r, column=6); apply_cell_format(c6, "MISSING: no direct ZIP mapping", is_missing=True)
        c7 = ws.cell(row=curr_r, column=7); apply_cell_format(c7, "MISSING: no direct ZIP mapping", is_missing=True)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Realtor.com ZIP Core Inventory ({raw_bundle['mf_realtor']['data_year']})", raw_bundle['mf_realtor']['retrieval_url'], "Months' Supply = Active Listings / Monthly Sales. Unmapped jurisdictions marked missing.")
    log_lineage(ws_title, t_m2_title, "realtor_zip.csv", "postal_code, active_listing_count, pending_listing_count", "Months' Supply = Active / (Sold / Months)", raw_bundle['mf_realtor']['data_year'], raw_bundle['mf_realtor']['retrieved_at'])

    return curr_r
