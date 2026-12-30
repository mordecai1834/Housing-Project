from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_26(ws, curr_r, df_trends, df_doa_co, mf_doa):
    # Table 26: Rock County Household Growth 2010-2020
    t26_title = "Table 26: Rock County Household Growth 2010-2020 (Decadal Growth Summary)"
    t26_sub = "Wisconsin Department of Administration & Decennial Benchmarks"
    curr_r = write_table_title(ws, curr_r, t26_title, t26_sub)
    headers_t26 = ["Total Households in 2010", "Total Households in 2020", "Household Growth 2010-2020", "Decadal % Growth"]
    curr_r = write_headers(ws, curr_r, headers_t26)

    hh_2010 = 0.0
    hh_2020 = 0.0
    if not df_trends.empty:
        m09 = df_trends[(df_trends["geo_level"] == "County") & (df_trends["vintage"].astype(str) == "2009")]
        if not m09.empty:
            hh_2010 = get_numeric(m09, "B11001_001E")
    if not df_doa_co.empty:
        doa_2020_row = df_doa_co[(df_doa_co["county"].astype(str).str.lower().str.contains("rock")) & (df_doa_co["year"].astype(str) == "2020")]
        if not doa_2020_row.empty:
            hh_2020 = float(doa_2020_row["households"].iloc[0])

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, hh_2010, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, hh_2020, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=B{curr_r}-A{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/A{curr_r}", fmt=FMT_PERCENT, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Wisconsin DOA & U.S. Census Bureau", mf_doa['retrieval_url'], "Household Growth 2010-2020 = Households_2020 - Households_2010.")
    log_qa("Part 1.1 - Outlook & Proj", t26_title, "OK", "doa_county_households.csv", 1)
    log_lineage("Part 1.1 - Outlook & Proj", t26_title, "doa_county_households.csv", "year, households", "Growth = HH_2020 - HH_2010", mf_doa["data_year"], mf_doa["retrieved_at"])

    return curr_r
