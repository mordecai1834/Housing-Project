from pipeline_config import NAR_CONFIG
from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_07(ws, curr_r):
    # Table 7: Typical Household Profile of a Homebuyer
    t7_title = "Table 7: Typical Household Profile of a Homebuyer (First-Time vs. Repeat Buyers)"
    t7_sub = f"{NAR_CONFIG['edition']} — Survey Period: {NAR_CONFIG['survey_period']}"
    curr_r = write_table_title(ws, curr_r, t7_title, t7_sub)
    headers_t7 = ["Homebuyer Characteristic", "First-Time Buyers", "Repeat Buyers"]
    curr_r = write_headers(ws, curr_r, headers_t7)

    ft = NAR_CONFIG["first_time"]
    rp = NAR_CONFIG["repeat"]
    nar_metrics = [
        ("Share of Total Buyers", ft["share_pct"], rp["share_pct"], FMT_PERCENT),
        ("Median Householder Age", f"{ft['median_age']} years", f"{rp['median_age']} years", None),
        ("Median Household Income", ft["median_income"], rp["median_income"], FMT_CURRENCY),
        ("Median Down Payment Share", ft["median_down_payment_pct"], rp["median_down_payment_pct"], FMT_PERCENT),
        ("All-Cash Purchase Share", ft["all_cash_pct"], rp["all_cash_pct"], FMT_PERCENT)
    ]

    for label, v_ft, v_rp, fmt in nar_metrics:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label, is_bold=True)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, v_ft, fmt=fmt)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, v_rp, fmt=fmt)
        curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"National Association of Realtors (NAR) — {NAR_CONFIG['edition']}",
        NAR_CONFIG["source_url"],
        "National survey benchmark, not Rock County administrative data. Per methodology instructions, 'All Buyers' combined medians are omitted to prevent invalid averaging of medians."
    )
    log_qa("Part 1 - Single-Family", t7_title, "OK", "NAR_CONFIG", len(nar_metrics))
    log_lineage("Part 1 - Single-Family", t7_title, "NAR_CONFIG (Survey Benchmark)", "first_time, repeat", "NAR Profile National Survey Constants", "2026", "2026-12-22")

    return curr_r
