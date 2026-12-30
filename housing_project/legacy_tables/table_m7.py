import pandas as pd
from legacy_tables.municipal_names import normalize_muni_name
from report.audit import MATCH_LOG_RECORDS, log_lineage
from report.formatting import FMT_NUMBER, FMT_PERCENT, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_m7(m_name, ws, curr_r, df_alice, clean_norm, counts, raw_bundle, ws_title):
    # Table M7: ALICE Households Breakdown
    t_m7_title = f"Table M7: ALICE Households in {m_name}"
    curr_r = write_table_title(ws, curr_r, t_m7_title, "United For ALICE Wisconsin Subcounty Dataset")
    headers_m7 = ["Total Households", "Households Below Poverty Line", "ALICE Households", "Total Below ALICE Threshold", "% of Households Below ALICE Threshold"]
    curr_r = write_headers(ws, curr_r, headers_m7)

    alice_match = pd.DataFrame()
    if not df_alice.empty:
        al_slice = df_alice[df_alice["GEO.display_label"].apply(normalize_muni_name) == clean_norm]
        if not al_slice.empty:
            alice_match = al_slice.iloc[[0]]
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "ALICE Subcounty", "Matched Name": al_slice["GEO.display_label"].iloc[0], "Status": "MATCHED"})
        else:
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "ALICE Subcounty", "Matched Name": "NO MATCH", "Status": "MISSING"})

    if not alice_match.empty:
        a_tot = float(alice_match["Households"].iloc[0])
        a_pov = float(alice_match["Poverty.Households"].iloc[0])
        a_alc = float(alice_match["ALICE.Households"].iloc[0])

        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, a_tot, fmt=FMT_NUMBER)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, a_pov, fmt=FMT_NUMBER)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, a_alc, fmt=FMT_NUMBER)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}+C{curr_r}", fmt=FMT_NUMBER, is_bold=True)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, f"=D{curr_r}/A{curr_r}", fmt=FMT_PERCENT, is_bold=True)
        curr_r += 1
    else:
        counts["missing"] += 1
        c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, "MISSING: not reported at MCD level", is_missing=True)
        c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, "MISSING: not reported at MCD level", is_missing=True)
        c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "MISSING: not reported at MCD level", is_missing=True)
        c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "MISSING: not reported at MCD level", is_missing=True)
        c5 = ws.cell(row=curr_r, column=5); apply_cell_format(c5, "MISSING: not reported at MCD level", is_missing=True)
        curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"United For ALICE Wisconsin ({raw_bundle['mf_alice']['data_year']})", raw_bundle['mf_alice']['retrieval_url'], "Total Below ALICE = Poverty + ALICE Households. Unincorporated towns not reported individually display missing annotations.")
    log_lineage(ws_title, t_m7_title, "alice_latest.xlsx (Subcounty)", "Households, Poverty.Households, ALICE.Households", "Below ALICE = Poverty + ALICE; % = Below / Total", raw_bundle['mf_alice']['data_year'], raw_bundle['mf_alice']['retrieved_at'])

    return curr_r
