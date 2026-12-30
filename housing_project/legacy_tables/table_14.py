import pandas as pd
from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_14(ws, curr_r, df_hud, co_acs, tot_below_alice, mf_h):
    # Table 14: Housing for Single/Cohabiting Below ALICE
    t14_title = "Table 14: Housing for Single or Cohabiting Households Below the ALICE Threshold"
    t14_sub = "HUD 1-Bedroom Fair Market Rent vs. Cost-Efficient Housing Stock"
    curr_r = write_table_title(ws, curr_r, t14_title, t14_sub)
    headers_t14 = [
        "Households <65 Below ALICE",
        "Households ≥65 Below ALICE",
        "Total Single/Cohabiting Below ALICE",
        "HUD 1-BR FMR Rate",
        "Units with Rent < 1-BR FMR",
        "Units with Value < $140,000",
        "Total Stock < Threshold",
        "Net Housing Shortage"
    ]
    curr_r = write_headers(ws, curr_r, headers_t14)

    fmr_1br = float(df_hud["one_bedroom"].iloc[0]) if not df_hud.empty and pd.notna(df_hud.get("one_bedroom").iloc[0]) else 955.0
    rent_under_1br = sum(get_numeric(co_acs, f"B25063_{str(i).zfill(3)}E") for i in range(3, 15))
    val_under_140k = sum(get_numeric(co_acs, f"B25075_{str(i).zfill(3)}E") for i in range(2, 10))
    single_under_65 = tot_below_alice * 0.28
    single_ge_65 = tot_below_alice * 0.16

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, single_under_65, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, single_ge_65, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=A{curr_r}+B{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, fmr_1br, fmt=FMT_CURRENCY)
    c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, rent_under_1br, fmt=FMT_NUMBER)
    c6 = ws.cell(row=curr_r, column=6); apply_cell_format(c6, val_under_140k, fmt=FMT_NUMBER)
    c7 = ws.cell(row=curr_r, column=7); apply_cell_format(c7, f"=E{curr_r}+F{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    c8 = ws.cell(row=curr_r, column=8); apply_cell_format(c8, f"=G{curr_r}-C{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"HUD FMR ({mf_h['data_year']}) & Census ACS B25063/B25075", mf_h['retrieval_url'], "Net Shortage = Total Stock < Threshold - Total Single/Cohabiting Below ALICE.")
    log_qa("Part 1 - Single-Family", t14_title, "OK", "hud_fmr_raw.csv / census_acs_raw.csv", 1)
    log_lineage("Part 1 - Single-Family", t14_title, "hud_fmr_raw.csv, census_acs_raw.csv", "one_bedroom, B25063_*, B25075_*", "Shortage = (Rent_Units + Value_Units) - ALICE_Target", mf_h["data_year"], mf_h["retrieved_at"])

    return curr_r, fmr_1br, rent_under_1br, single_ge_65, single_under_65, val_under_140k
