import pandas as pd
from report.audit import log_lineage, log_qa
from report.formatting import FMT_DECIMAL, FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_02(ws, curr_r, df_realtor, mf_r):
    # Table 2: Historical Annual Months' Inventory (2016-2026)
    t2_title = "Table 2: Rock County Annual Months' Inventory: Single-Family Homes (2016-2026)"
    t2_sub = "Historical Trajectory of Inventory, Pending Sales, and Months' Supply"
    curr_r = write_table_title(ws, curr_r, t2_title, t2_sub)
    headers_t2 = ["Year", "Homes Sold (Pending Proxy)", "Months in Period", "Average Sold Per Month", "Average Active Listings", "Months' Supply of Housing", "Absorption Rate"]
    curr_r = write_headers(ws, curr_r, headers_t2)

    df_realtor["year"] = df_realtor["month_date_yyyymm"].astype(str).str[:4]
    df_realtor["act_num"] = pd.to_numeric(df_realtor["active_listing_count"], errors="coerce")
    df_realtor["pend_num"] = pd.to_numeric(df_realtor["pending_listing_count"], errors="coerce")
    ann_grp = df_realtor.groupby("year").agg({"act_num": "mean", "pend_num": ["sum", "count", "mean"]}).reset_index()
    ann_grp.columns = ["year", "act_avg", "pend_sum", "mo_cnt", "pend_avg"]
    ann_grp = ann_grp.sort_values("year")

    for _, a_row in ann_grp.iterrows():
        yr_val = str(a_row["year"])
        if yr_val == "2026":
            yr_val += " (Partial through Nov)"
        p_sum = float(a_row["pend_sum"])
        m_cnt = int(a_row["mo_cnt"])
        act_v = float(a_row["act_avg"])

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, yr_val)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, p_sum, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, m_cnt, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}/C{curr_r}", fmt=FMT_NUMBER)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, act_v, fmt=FMT_NUMBER)
        c6 = ws.cell(row=curr_r, column=6); apply_cell_format(c6, f"=E{curr_r}/D{curr_r}", fmt=FMT_DECIMAL)
        c7 = ws.cell(row=curr_r, column=7); apply_cell_format(c7, f"=1/F{curr_r}", fmt=FMT_PERCENT)
        curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"Realtor.com Historical Core Metrics ({mf_r['data_year']})",
        f"{mf_r['retrieval_url']}",
        "Average Sold Per Month = Homes Sold / Months. Months' Supply = Active Listings / Average Sold Per Month. Absorption Rate = 1 / Months' Supply."
    )
    log_qa("Part 1 - Single-Family", t2_title, "OK", "realtor_county.csv", len(ann_grp))
    log_lineage("Part 1 - Single-Family", t2_title, "realtor_county.csv", "month_date_yyyymm, active_listing_count, pending_listing_count", "Months' Supply = Active / (Sold / Months)", mf_r["data_year"], mf_r["retrieved_at"])

    return curr_r
