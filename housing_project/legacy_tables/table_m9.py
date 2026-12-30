from legacy_tables.municipal_names import normalize_muni_name
from report.audit import MATCH_LOG_RECORDS, log_lineage
from report.formatting import FMT_NUMBER, apply_cell_format, write_footnote_block, write_headers, write_table_title


def build_table_m9(m_name, ws, curr_r, df_doa, clean_norm, built_2010, raw_bundle, ws_title):
    # Table M9: Projected Household Growth & Housing Shortage to 2030
    t_m9_title = f"Table M9: {m_name} Projected Household Growth"
    curr_r = write_table_title(ws, curr_r, t_m9_title, "Wisconsin DOA Projections & Housing Shortage Calculation")
    headers_m9 = ["Housing Units Built Since 2010", "Adjusted DOA Proj Household Growth 2020-2030", "Projected Housing Shortage Per Year", "Projected Housing Shortage by 2030"]
    curr_r = write_headers(ws, curr_r, headers_m9)

    m_doa_2020, m_doa_2030 = 0.0, 0.0
    if not df_doa.empty:
        d_slice = df_doa[df_doa["name"].apply(normalize_muni_name) == clean_norm]
        if not d_slice.empty:
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "WI DOA Municipal Projections", "Matched Name": d_slice["name"].iloc[0], "Status": "MATCHED"})
            for _, d_r in d_slice.iterrows():
                yr_i = int(d_r["year"])
                val_i = float(d_r["households"])
                if yr_i == 2020: m_doa_2020 = val_i
                elif yr_i == 2030: m_doa_2030 = val_i
        else:
            MATCH_LOG_RECORDS.append({"Municipality": m_name, "Source": "WI DOA Municipal Projections", "Matched Name": "NO MATCH", "Status": "MISSING"})

    doa_m_growth = m_doa_2030 - m_doa_2020

    c1 = ws.cell(row=curr_r, column=1); apply_cell_format(c1, built_2010, fmt=FMT_NUMBER)
    c2 = ws.cell(row=curr_r, column=2); apply_cell_format(c2, doa_m_growth, fmt=FMT_NUMBER)
    c3 = ws.cell(row=curr_r, column=3); apply_cell_format(c3, f"=(A{curr_r}-B{curr_r})/10", fmt=FMT_NUMBER, is_bold=True)
    c4 = ws.cell(row=curr_r, column=4); apply_cell_format(c4, f"=A{curr_r}-B{curr_r}", fmt=FMT_NUMBER, is_bold=True)
    curr_r += 1

    curr_r = write_footnote_block(ws, curr_r, f"Wisconsin DOA Municipal Projections & Census ACS B25034", raw_bundle['mf_doa']['retrieval_url'], "Shortage by 2030 = Units Built Since 2010 - DOA Projected Growth. Shortage Per Year = Shortage / 10. Negative = Deficit.")
    log_lineage(ws_title, t_m9_title, "doa_muni_households.csv, census_acs_raw.csv", "year, households, B25034_*", "Shortage = Built - Growth; Annual = Shortage / 10", raw_bundle['mf_doa']['data_year'], raw_bundle['mf_doa']['retrieved_at'])

    return curr_r
