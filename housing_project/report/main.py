import traceback
import openpyxl
from legacy_tables.municipal import build_municipal_sheet
from legacy_tables.part1 import build_part1_single_family_tables
from legacy_tables.part1_1 import build_part1_1_projections_tables
from legacy_tables.part2 import build_part2_rental_tables
from pipeline_config import COUNTY_FIPS, COUNTY_NAME, OUTPUT_DIR, REPORT_OUTPUT_EXCEL, STATE_FIPS
from report.add_part1_charts import add_part1_charts
from report.add_part2_charts import add_part2_charts
from report.audit import QA_RECORDS, log_qa, write_lineage_sheet, write_manual_inputs_sheet, write_municipality_index_sheet, write_qa_report_sheet
from report.formatting import autofit_worksheet_columns, safe_save_workbook
from report.loaders import get_manifest_source_info, load_raw_csv, logger


OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    logger.info("Starting Complete Housing Report Workbook Generation...")
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    
    # ----------------------------------------------------
    # TAB 1: Part 1 - Single-Family Housing (Tables 1-23)
    # ----------------------------------------------------
    ws_sf = wb.create_sheet(title="Part 1 - Single-Family")
    ws_sf.views.sheetView[0].showGridLines = True
    
    try:
        build_part1_single_family_tables(ws_sf)
        add_part1_charts(ws_sf)
        autofit_worksheet_columns(ws_sf, 1, 10)
        ws_sf.freeze_panes = "A2"
    except Exception as e:
        logger.error(f"Error building Part 1 Single-Family sheet: {e}\n{traceback.format_exc()}")
        log_qa("Part 1 - Single-Family", "Sheet Generation", "FAILED", "Various", 0, warnings=str(e))

    # ----------------------------------------------------
    # TAB 2: Part 1.1 - Outlook & Projections (Tables 24-33)
    # ----------------------------------------------------
    ws_proj = wb.create_sheet(title="Part 1.1 - Outlook & Proj")
    ws_proj.views.sheetView[0].showGridLines = True
    
    try:
        build_part1_1_projections_tables(ws_proj)
        autofit_worksheet_columns(ws_proj, 1, 10)
        ws_proj.freeze_panes = "A2"
    except Exception as e:
        logger.error(f"Error building Part 1.1 Projections sheet: {e}\n{traceback.format_exc()}")
        log_qa("Part 1.1 - Outlook & Proj", "Sheet Generation", "FAILED", "Various", 0, warnings=str(e))

    # ----------------------------------------------------
    # TAB 3: Part 2 - Rental & MultiFamily Housing (Tables 34-40)
    # ----------------------------------------------------
    ws_rent = wb.create_sheet(title="Part 2 - Rental & MultiFamily")
    ws_rent.views.sheetView[0].showGridLines = True
    
    try:
        build_part2_rental_tables(ws_rent)
        add_part2_charts(ws_proj, ws_rent)
        autofit_worksheet_columns(ws_rent, 1, 10)
        ws_rent.freeze_panes = "A2"
    except Exception as e:
        logger.error(f"Error building Part 2 Rental sheet: {e}\n{traceback.format_exc()}")
        log_qa("Part 2 - Rental & MultiFamily", "Sheet Generation", "FAILED", "Various", 0, warnings=str(e))

    # ----------------------------------------------------
    # PART 3: DYNAMIC 29-MUNICIPALITY LOOP (Tables M1-M9)
    # ----------------------------------------------------
    df_munis = load_raw_csv("municipalities.csv")
    if df_munis.empty:
        logger.error("municipalities.csv is empty or missing! Skipping municipal loop.")
    else:
        logger.info(f"Loaded {len(df_munis)} municipalities from raw_data/municipalities.csv.")
        
        raw_bundle = {
            "acs": load_raw_csv("census_acs_raw.csv"),
            "bps_place": load_raw_csv("census_permits_place.csv"),
            "doa_muni": load_raw_csv("doa_muni_households.csv"),
            "alice_subcounty": load_raw_csv("alice__Subcounty.csv"),
            "county_zips": load_raw_csv("county_zips.csv"),
            "realtor_zip": load_raw_csv("realtor_zip.csv"),
            "mf_acs": get_manifest_source_info("Census ACS 5-Year"),
            "mf_bps": get_manifest_source_info("Census BPS - Place (municipal)"),
            "mf_doa": get_manifest_source_info("WI DOA Municipal Projections"),
            "mf_alice": get_manifest_source_info("United For ALICE Wisconsin"),
            "mf_realtor": get_manifest_source_info("Realtor.com ZIP Inventory"),
            "used_titles": set()
        }

        muni_index_records = []
        for _, m_row in df_munis.iterrows():
            m_dict = m_row.to_dict()
            try:
                s_title, counts = build_municipal_sheet(wb, m_dict, raw_bundle)
                muni_index_records.append({
                    "muni_name": m_dict["muni_name"],
                    "muni_type": m_dict.get("muni_type", "MCD"),
                    "sheet_title": s_title,
                    "counts": counts
                })
            except Exception as e:
                logger.error(f"Failed to build sheet for municipality {m_dict.get('muni_name')}: {e}\n{traceback.format_exc()}")
                log_qa(m_dict.get('muni_name', 'Muni'), "Municipal Sheet Generation", "FAILED", "Various", 0, warnings=str(e))

        write_municipality_index_sheet(wb, muni_index_records)

    # ----------------------------------------------------
    # AUDIT & LINEAGE SHEETS (Lineage, QA_Report, Manual_Inputs)
    # ----------------------------------------------------
    write_lineage_sheet(wb)
    write_qa_report_sheet(wb)
    write_manual_inputs_sheet(wb)

    sheet_order = ["Part 1 - Single-Family", "Part 1.1 - Outlook & Proj", "Part 2 - Rental & MultiFamily", "Municipality_Index"]
    existing_sheets = wb.sheetnames
    
    final_order = []
    for s in sheet_order:
        if s in existing_sheets:
            final_order.append(s)
    for s in existing_sheets:
        if s not in final_order and s not in ("Lineage", "QA_Report", "Manual_Inputs"):
            final_order.append(s)
    for s in ("Lineage", "QA_Report", "Manual_Inputs"):
        if s in existing_sheets:
            final_order.append(s)

    wb._sheets = [wb[s] for s in final_order if s in wb]

    saved_path = safe_save_workbook(wb, REPORT_OUTPUT_EXCEL)
    logger.info(f"Successfully generated Master Housing Report Workbook at: {saved_path}")

    print("\n" + "=" * 125)
    print(f"  PHASE 2 COMPLETE REPORT BUILD SUMMARY — {COUNTY_NAME.upper()} COUNTY, WI (FIPS {STATE_FIPS}{COUNTY_FIPS})")
    print("=" * 125)
    print(f"{'Sheet':<32} | {'Table Title':<42} | {'Status':<8} | {'Rows':>5} | Missing / LowRel")
    print("-" * 125)
    for q in QA_RECORDS:
        print(f"{q['Sheet'][:31]:<32} | {q['Table Title'][:40]:<42} | {q['Status']:<8} | {q['Rows']:>5} | M:{q['Missing Cells']} / L:{q['Low Reliability Cells']}")
    print("-" * 125)
    print(f"Master Workbook : {saved_path.resolve()}")
    print("=" * 125 + "\n")
