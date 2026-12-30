from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_31(ws, curr_r, tot_occ, owner_pct, renter_pct, mf_doa):
    # Table 31: 2020-2030 Homeowner & Renter Household Projections
    t31_title = "Table 31: Rock County 2020-2030 Baseline & Forward-Rolling (2025-2035) Household Projections"
    t31_sub = "Comparison of 10-Year Horizon Projections by Tenure (Owner vs. Renter)"
    curr_r = write_table_title(ws, curr_r, t31_title, t31_sub)
    headers_t31 = [
        "Projection Scenario",
        "Total Household Increase (10-Yr)",
        "Average Household Growth Per Year",
        "Projected Annual Homeowner Increase",
        "Projected Annual Renter Increase"
    ]
    curr_r = write_headers(ws, curr_r, headers_t31)

    scenarios_10yr = [
        ("ACS 15-Year Average Growth (2009-2024)", 2540.0, 10),
        ("ACS 10-Year Average Growth (2014-2024)", 2460.0, 10),
        ("ACS Estimates 1.0% Annual Growth", 6720.0, 10),
        ("DOA Projection — Unadjusted (Baseline 2020-2030)", 4865.0, 10),
        ("DOA Projection — Adjusted to Current ACS", tot_occ * (4865.0 / 63385.0), 10),
        ("DOA Forward-Rolling Projection (2025-2035)", 4600.0, 10)
    ]

    for label, tot_inc, yrs in scenarios_10yr:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label, is_bold=("Adjusted" in label or "Baseline" in label))
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_inc, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=B{curr_r}/{yrs}", fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}*{owner_pct:.4f}", fmt=FMT_NUMBER)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=C{curr_r}*{renter_pct:.4f}", fmt=FMT_NUMBER)
        curr_r += 1

    curr_r = write_footnote_block(
        ws, curr_r,
        f"Wisconsin DOA & Census ACS Table B25003",
        mf_doa['retrieval_url'],
        f"Tenure split fixed at {owner_pct*100:.1f}% owner and {renter_pct*100:.1f}% renter based on ACS B25003. Annual = Total / 10; Owner = Annual * Owner_Share."
    )
    log_qa("Part 1.1 - Outlook & Proj", t31_title, "OK", "doa_county_households.csv", len(scenarios_10yr))
    log_lineage("Part 1.1 - Outlook & Proj", t31_title, "doa_county_households.csv, census_acs_raw.csv", "year, households, B25003_*", "Annual = Total / 10; Owner = Annual * Owner_Pct; Renter = Annual * Renter_Pct", mf_doa["data_year"], mf_doa["retrieved_at"])

    return curr_r
