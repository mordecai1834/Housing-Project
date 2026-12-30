from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_12(ws, curr_r, co_matrix, co_acs, mf_a):
    # Table 12: Rock County Homeowner Spending on Housing (Tiers by Count)
    t12_title = "Table 12: Rock County Homeowner Household Spending on Housing"
    t12_sub = "U.S. Census Bureau ACS Table B25091 (Counts Spending >30% and >20%)"
    curr_r = write_table_title(ws, curr_r, t12_title, t12_sub)
    headers_t12 = ["Yearly Income Bracket", "Total Homeowner Households", "Households Spending >30% of Income", "Households Spending >20% of Income"]
    curr_r = write_headers(ws, curr_r, headers_t12)

    t12_start = curr_r
    for label, tot_c, l20_c, m20_c, g30_c in co_matrix:
        tot_v = get_numeric(co_acs, tot_c)
        g30_v = get_numeric(co_acs, g30_c)
        ge20_v = get_numeric(co_acs, m20_c) + g30_v

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, tot_v, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, g30_v, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, ge20_v, fmt=FMT_NUMBER)
        curr_r += 1

    t12_end = curr_r - 1
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, f"=SUM(B{t12_start}:B{t12_end})", fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=SUM(C{t12_start}:C{t12_end})", fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=SUM(D{t12_start}:D{t12_end})", fmt=FMT_NUMBER, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"U.S. Census Bureau ACS Table B25091 ({mf_a['data_year']})", mf_a['retrieval_url'], "Tabulates counts spending >30% and >20% (moderate + severe burden).")
    log_qa("Part 1 - Single-Family", t12_title, "OK", "census_acs_raw.csv", len(co_matrix) + 1)
    log_lineage("Part 1 - Single-Family", t12_title, "census_acs_raw.csv", "B25091_*", "Total = SUM(B_start:B_end)", mf_a["data_year"], mf_a["retrieved_at"])

    return curr_r
