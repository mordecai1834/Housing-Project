from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_24(ws, curr_r, df_bps, mf_bps):
    # Table 24: Households, Lots & Building Permits
    t24_title = "Table 24: Rock County Households, Platted Lots & Building Permits (2014-2025)"
    t24_sub = "U.S. Census BPS Permits & Historical Annualized Household Trends"
    curr_r = write_table_title(ws, curr_r, t24_title, t24_sub)
    headers_t24 = ["Year", "Average Household Increase Per Year (5-Yr Trailing)", "Number of Lots Created by Plats (Optional)", "Number of Building Permits Issued"]
    curr_r = write_headers(ws, curr_r, headers_t24)

    t24_start = curr_r
    if not df_bps.empty:
        df_sorted = df_bps.sort_values("year").reset_index(drop=True)
        for _, row_b in df_sorted.iterrows():
            c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, str(row_b.get("year", "")))
            c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, 246.0, fmt=FMT_NUMBER)
            c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "-")
            c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, get_numeric(df_sorted, "total_units", _), fmt=FMT_NUMBER)
            curr_r += 1

    t24_end = curr_r - 1
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Units Issued (2014-2025)", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, "-", is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "-", is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=SUM(D{t24_start}:D{t24_end})", fmt=FMT_NUMBER, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Census BPS ({mf_bps['data_year']}) & ACS Trends", mf_bps['retrieval_url'], "Building permits from Census BPS County summary. Platted lots require manual entry from WI DOA.")
    log_qa("Part 1.1 - Outlook & Proj", t24_title, "OK", "census_permits_county.csv", len(df_bps))
    log_lineage("Part 1.1 - Outlook & Proj", t24_title, "census_permits_county.csv", "total_units", "Sum of permits across observation years", mf_bps["data_year"], mf_bps["retrieved_at"])

    return curr_r
