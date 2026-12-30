import pandas as pd
from pipeline_config import COUNTY_NAME
from report.audit import log_lineage, log_qa
from report.formatting import FMT_DECIMAL, FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_01(ws, curr_r, df_realtor, mf_r):
    # Table 1: Current 12-Month Trailing Months' Supply
    t1_title = "Table 1: Rock County Months' Inventory of Single-Family Homes (Current 12-Month Trailing)"
    t1_sub = "Realtor.com Core Listing Metrics 12-Month Rolling Inventory & Absorption Rate"
    curr_r = write_table_title(ws, curr_r, t1_title, t1_sub)
    headers_t1 = ["Geography", "Period (Trailing 12-Mo)", "Active Listings (For Sale)", "Pending Listings (Monthly Sales Proxy)", "Months' Supply of Housing", "Absorption Rate"]
    curr_r = write_headers(ws, curr_r, headers_t1)
    
    df_realtor["month_dt"] = pd.to_datetime(df_realtor["month_date_yyyymm"], format="%Y%m", errors="coerce")
    df_sorted = df_realtor.dropna(subset=["month_dt"]).sort_values("month_dt", ascending=False).reset_index(drop=True)
    recent_12 = df_sorted.head(12)
    active_avg = pd.to_numeric(recent_12["active_listing_count"], errors="coerce").mean()
    pending_avg = pd.to_numeric(recent_12["pending_listing_count"], errors="coerce").mean()
    latest_month_str = str(df_sorted["month_date_yyyymm"].iloc[0]) if not df_sorted.empty else "Latest"

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, f"{COUNTY_NAME} County")
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, f"12-Mo Trailing to {latest_month_str}")
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, active_avg, fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, pending_avg, fmt=FMT_NUMBER)
    c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=C{curr_r}/D{curr_r}", fmt=FMT_DECIMAL)
    c6 = ws.cell(row=curr_r, column=6); apply_cell_format(c6, f"=1/E{curr_r}", fmt=FMT_PERCENT)
    curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"Realtor.com Core Listing Metrics ({mf_r['data_year']})",
        f"{mf_r['retrieval_url']} (Retrieved: {mf_r['retrieved_at']})",
        "Months' Supply = Active Listings / Monthly Sales. Absorption Rate = 1 / Months' Supply. Realtor.com pending listings used as sales rate proxy. [VERIFY]."
    )
    log_qa("Part 1 - Single-Family", t1_title, "OK", "realtor_county.csv", 1)
    log_lineage("Part 1 - Single-Family", t1_title, "realtor_county.csv", "month_date_yyyymm, active_listing_count, pending_listing_count", "Months' Supply = Active / Pending; Absorption = 1 / Months' Supply", mf_r["data_year"], mf_r["retrieved_at"])

    return curr_r
