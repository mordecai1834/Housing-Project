import pandas as pd
from typing import Dict, Tuple, Any
from legacy_tables.municipal_names import normalize_muni_name
from report.add_municipal_charts import add_municipal_charts
from report.audit import MATCH_LOG_RECORDS, log_qa
from report.formatting import autofit_worksheet_columns, sanitize_sheet_title
from legacy_tables.table_m1 import build_table_m1
from legacy_tables.table_m2 import build_table_m2
from legacy_tables.table_m3 import build_table_m3
from legacy_tables.table_m4 import build_table_m4
from legacy_tables.table_m5 import build_table_m5
from legacy_tables.table_m6 import build_table_m6
from legacy_tables.table_m7 import build_table_m7
from legacy_tables.table_m8 import build_table_m8
from legacy_tables.table_m9 import build_table_m9


def build_municipal_sheet(wb, muni_row: Dict[str, Any], raw_bundle: Dict[str, pd.DataFrame]) -> Tuple[str, Dict[str, Any]]:
    m_name = muni_row["muni_name"]
    m_type = muni_row.get("muni_type", "MCD")
    clean_norm = normalize_muni_name(m_name)
    counts = {"missing": 0, "substitute": 0, "estimated": 0, "low_rel": 0}
    
    ws_title = sanitize_sheet_title(m_name, m_type, raw_bundle["used_titles"])
    ws = wb.create_sheet(title=ws_title)
    ws.views.sheetView[0].showGridLines = True
    curr_r = 1

    df_acs = raw_bundle["acs"]
    df_bps = raw_bundle["bps_place"]
    df_doa = raw_bundle["doa_muni"]
    df_alice = raw_bundle["alice_subcounty"]
    df_zips = raw_bundle["county_zips"]
    df_realtor_zip = raw_bundle["realtor_zip"]

    muni_acs = pd.DataFrame()
    if not df_acs.empty:
        match_acs = df_acs[df_acs["muni_name"].astype(str).str.lower() == m_name.lower()]
        if match_acs.empty:
            match_acs = df_acs[df_acs["muni_name"].apply(normalize_muni_name) == clean_norm]
        if not match_acs.empty:
            muni_acs = match_acs.iloc[[0]]
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "Census ACS", "Matched Name": muni_acs["muni_name"].iloc[0], "Status": "MATCHED"})
        else:
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "Census ACS", "Matched Name": "NO MATCH", "Status": "MISSING"})

    mapped_zip = None
    if not df_zips.empty:
        z_match = df_zips[df_zips["zip"].astype(str).str.contains(clean_norm, case=False)]
        if not z_match.empty:
            mapped_zip = str(z_match["zip"].iloc[0])

    curr_r = build_table_m1(m_name, ws, curr_r, muni_acs, mapped_zip, df_realtor_zip, counts, raw_bundle, ws_title)
    curr_r = build_table_m2(m_name, ws, curr_r, mapped_zip, df_realtor_zip, counts, raw_bundle, ws_title)
    curr_r = build_table_m3(m_name, ws, curr_r, df_bps, clean_norm, counts, raw_bundle, ws_title)
    curr_r, t4_end, t4_start = build_table_m4(m_name, ws, curr_r, muni_acs, counts, raw_bundle, ws_title)
    curr_r, tot_renters_m5 = build_table_m5(m_name, ws, curr_r, muni_acs, raw_bundle, ws_title)
    curr_r = build_table_m6(m_name, ws, curr_r, muni_acs, tot_renters_m5, raw_bundle, ws_title)
    curr_r = build_table_m7(m_name, ws, curr_r, df_alice, clean_norm, counts, raw_bundle, ws_title)
    built_2010, curr_r = build_table_m8(m_name, ws, curr_r, raw_bundle, muni_acs, ws_title)
    curr_r = build_table_m9(m_name, ws, curr_r, df_doa, clean_norm, built_2010, raw_bundle, ws_title)

    autofit_worksheet_columns(ws, 1, 8)
    ws.freeze_panes = "A2"

    add_municipal_charts(ws, t4_start, t4_end)
    log_qa(ws_title, f"{m_name} Profile (M1-M9)", "OK", "census_acs_raw.csv / doa_muni / bps / alice", curr_r, missing_cnt=counts["missing"], low_rel_cnt=counts["low_rel"])
    return ws_title, counts
