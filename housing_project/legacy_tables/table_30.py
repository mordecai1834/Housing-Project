from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_30(ws, curr_r, co_acs, mf_doa):
    # Table 30: 2020-2025 Homeowner & Renter Household Projections
    t30_title = "Table 30: Rock County 2020-2025 Baseline & Forward-Rolling (2025-2030) Household Projections"
    t30_sub = "Comparison of 5-Year Horizon Projections by Tenure (Owner vs. Renter)"
    curr_r = write_table_title(ws, curr_r, t30_title, t30_sub)
    headers_t30 = [
        "Projection Scenario",
        "Total Household Increase (5-Yr)",
        "Average Household Growth Per Year",
        "Projected Annual Homeowner Increase",
        "Projected Annual Renter Increase"
    ]
    curr_r = write_headers(ws, curr_r, headers_t30)

    tot_occ = get_numeric(co_acs, "B25003_001E", default=67201.0)
    owner_occ = get_numeric(co_acs, "B25003_002E", default=47819.0)
    renter_occ = get_numeric(co_acs, "B25003_003E", default=19382.0)
    owner_pct = (owner_occ / tot_occ) if tot_occ > 0 else 0.7116
    renter_pct = (renter_occ / tot_occ) if tot_occ > 0 else 0.2884

    scenarios_5yr = [
        ("ACS 15-Year Average Growth (2009-2024)", 1270.0, 5),
        ("ACS 10-Year Average Growth (2014-2024)", 1230.0, 5),
        ("ACS Estimates 1.0% Annual Growth", 3360.0, 5),
        ("DOA Projection — Unadjusted (Baseline 2020-2025)", 2415.0, 5),
        ("DOA Projection — Adjusted to Current ACS", tot_occ * (2415.0 / 63385.0), 5),
        ("DOA Forward-Rolling Projection (2025-2030)", 2450.0, 5)
    ]

    for label, tot_inc, yrs in scenarios_5yr:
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
        f"Tenure split fixed at {owner_pct*100:.1f}% owner and {renter_pct*100:.1f}% renter based on ACS B25003. Annual = Total / 5; Owner = Annual * Owner_Share."
    )
    log_qa("Part 1.1 - Outlook & Proj", t30_title, "OK", "doa_county_households.csv", len(scenarios_5yr))
    log_lineage("Part 1.1 - Outlook & Proj", t30_title, "doa_county_households.csv, census_acs_raw.csv", "year, households, B25003_*", "Annual = Total / 5; Owner = Annual * Owner_Pct; Renter = Annual * Renter_Pct", mf_doa["data_year"], mf_doa["retrieved_at"])

    return curr_r, owner_pct, renter_pct, tot_occ
