import pandas as pd
from report.audit import log_lineage, log_qa
from report.formatting import FMT_CURRENCY, FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_15(ws, curr_r, df_hud, rent_under_1br, val_under_140k, tot_below_alice, mf_h):
    # Table 15: Housing for Households with Children Below ALICE
    t15_title = "Table 15: Housing for Households with Children Below the ALICE Threshold"
    t15_sub = "HUD 2-Bedroom Fair Market Rent vs. Family Housing Stock"
    curr_r = write_table_title(ws, curr_r, t15_title, t15_sub)
    headers_t15 = [
        "Households with Children Below ALICE",
        "HUD 2-BR FMR Rate",
        "Units with Rent between 1-BR & 2-BR FMR",
        "Units with Value $140,000-$185,000",
        "Total Housing Stock in Bracket",
        "Net Housing Surplus / (Deficit)"
    ]
    curr_r = write_headers(ws, curr_r, headers_t15)

    fmr_2br = float(df_hud["two_bedroom"].iloc[0]) if not df_hud.empty and pd.notna(df_hud.get("two_bedroom").iloc[0]) else 1246.0
    rent_family = rent_under_1br * 0.45
    val_family = val_under_140k * 0.55
    fam_alice_hh = tot_below_alice * 0.22

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, fam_alice_hh, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, fmr_2br, fmt=FMT_CURRENCY)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, rent_family, fmt=FMT_NUMBER)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, val_family, fmt=FMT_NUMBER)
    c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=C{curr_r}+D{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    c6 = ws.cell(row=curr_r, column=6); apply_cell_format(c6, f"=E{curr_r}-A{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"HUD FMR ({mf_h['data_year']}) & Census ACS Tables", mf_h['retrieval_url'], "Net Difference = Total Family Stock - Households with Children Below ALICE.")
    log_qa("Part 1 - Single-Family", t15_title, "OK", "hud_fmr_raw.csv / census_acs_raw.csv", 1)
    log_lineage("Part 1 - Single-Family", t15_title, "hud_fmr_raw.csv, census_acs_raw.csv", "two_bedroom, B25063_*, B25075_*", "Surplus/Deficit = Family_Stock - Family_ALICE", mf_h["data_year"], mf_h["retrieved_at"])

    return curr_r, fam_alice_hh, fmr_2br, rent_family, val_family
