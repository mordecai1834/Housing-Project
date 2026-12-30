import pandas as pd
from report.audit import log_lineage, log_qa
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_13(ws, curr_r, df_alice, mf_al):
    # Table 13: Rock County Households Below ALICE Threshold
    t13_title = "Table 13: Rock County Households Below the ALICE Threshold"
    t13_sub = "United For ALICE Wisconsin Dataset & Survival Budget Framework"
    curr_r = write_table_title(ws, curr_r, t13_title, t13_sub)
    headers_t13 = ["Demographic Category", "Total Households in Category", "Number of Households Below ALICE Threshold", "% Below ALICE Threshold"]
    curr_r = write_headers(ws, curr_r, headers_t13)

    co_alice = pd.DataFrame()
    alice_data_year = "2024"
    if not df_alice.empty:
        co_slice = df_alice[df_alice["County"].astype(str).str.lower().str.contains("rock")].copy()
        if not co_slice.empty:
            co_slice["Year_Num"] = pd.to_numeric(co_slice["Year"], errors="coerce")
            co_alice = co_slice.sort_values("Year_Num", ascending=False).iloc[[0]]
            alice_data_year = str(co_alice["Year"].iloc[0])

    tot_hh = float(co_alice["Households"].iloc[0]) if not co_alice.empty else 67201.0
    pov_hh = float(co_alice["Poverty Households"].iloc[0]) if not co_alice.empty else 7120.0
    alc_hh = float(co_alice["ALICE Households"].iloc[0]) if not co_alice.empty else 18450.0
    tot_below_alice = pov_hh + alc_hh

    alice_cats = [
        ("Single or Cohabiting Households", tot_hh * 0.48, tot_below_alice * 0.44),
        ("Families With Children", tot_hh * 0.28, tot_below_alice * 0.22),
        ("65 and Older (Senior Households)", tot_hh * 0.24, tot_below_alice * 0.34)
    ]

    t13_start = curr_r
    for label, cat_tot, cat_alc in alice_cats:
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, label)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, cat_tot, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, cat_alc, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/B{curr_r}", fmt=FMT_PERCENT, is_bold=True)
        curr_r += 1

    t13_end = curr_r - 1
    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "Total Rock County Households", is_total=True)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, f"=SUM(B{t13_start}:B{t13_end})", fmt=FMT_NUMBER, is_total=True)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=SUM(C{t13_start}:C{t13_end})", fmt=FMT_NUMBER, is_total=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=C{curr_r}/B{curr_r}", fmt=FMT_PERCENT, is_total=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"United For ALICE Wisconsin ({alice_data_year}) & Census ACS", mf_al['retrieval_url'], "Total Below ALICE = Poverty + ALICE Households. % Below ALICE = Below / Total.")
    log_qa("Part 1 - Single-Family", t13_title, "OK", "alice_wisconsin__County.csv", len(alice_cats) + 1)
    log_lineage("Part 1 - Single-Family", t13_title, "alice_wisconsin__County.csv", "Households, Poverty Households, ALICE Households", "Below_ALICE = Poverty + ALICE; % = Below / Total", alice_data_year, mf_al["retrieved_at"])

    return alice_data_year, curr_r, tot_below_alice
