import pandas as pd
from legacy_tables.municipal_names import normalize_muni_name
from report.audit import MATCH_LOG_RECORDS, log_lineage
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title
from report.loaders import get_numeric


def build_table_m3(m_name, ws, curr_r, df_bps, clean_norm, counts, raw_bundle, ws_title):
    # Table M3: Annual Building Permits Authorized
    t_m3_title = f"Table M3: {m_name} Building Permits Authorized (2014-2025)"
    curr_r = write_table_title(ws, curr_r, t_m3_title, "Census Building Permits Survey (BPS) Municipal Place Reporting")
    headers_m3 = ["Year", "Single-Family + Two-Family Units", "Multi-Family (3+) Units", "Total Units Authorized by Permits"]
    curr_r = write_headers(ws, curr_r, headers_m3)

    bps_match = pd.DataFrame()
    if not df_bps.empty:
        bps_slice = df_bps[df_bps["place_name"].apply(normalize_muni_name) == clean_norm].copy()
        if not bps_slice.empty:
            bps_match = bps_slice.sort_values("year")
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "Census BPS Place", "Matched Name": bps_slice["place_name"].iloc[0], "Status": "MATCHED"})
        else:
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "Census BPS Place", "Matched Name": "NO MATCH", "Status": "MISSING"})

    if not bps_match.empty and not bps_match["year"].str.contains("ALL", na=False).all():
        for _, b_row in bps_match.iterrows():
            sf2 = get_numeric(bps_match, "single_family_units", _) + get_numeric(bps_match, "two_family_units", _)
            mf3 = get_numeric(bps_match, "three_four_family_units", _) + get_numeric(bps_match, "five_plus_family_units", _)
            c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, str(b_row.get("year", "")))
            c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, sf2, fmt=FMT_NUMBER)
            c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, mf3, fmt=FMT_NUMBER)
            c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=B{curr_r}+C{curr_r}", fmt=FMT_NUMBER, is_bold=True)
            curr_r += 1
    else:
        counts["missing"] += 1
        for yr_i in range(2014, 2026):
            c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, str(yr_i))
            c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, "MISSING: does not report permits (not in BPS)", is_missing=True)
            c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, "MISSING: does not report permits (not in BPS)", is_missing=True)
            c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, "MISSING: does not report permits (not in BPS)", is_missing=True)
            curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Census BPS ({raw_bundle['mf_bps']['data_year']})", raw_bundle['mf_bps']['retrieval_url'], "Total Units = Single/Two-Family + Multi-Family. Zero (0) indicates zero permits issued; missing indicates non-reporting office.")
    log_lineage(ws_title, t_m3_title, "census_permits_place.csv", "single_family_units, two_family_units, three_four_family_units, five_plus_family_units", "Total Units = B + C", raw_bundle['mf_bps']['data_year'], raw_bundle['mf_bps']['retrieved_at'])

    return curr_r
