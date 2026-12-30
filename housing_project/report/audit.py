from typing import Dict, List, Any
from openpyxl.styles import Font, PatternFill
from report.formatting import BOLD_TOTAL_FONT, DATA_FONT, GRAY_MISSING_FILL, SUBTITLE_FONT, TABLE_TITLE_FONT, YELLOW_LOW_REL_FILL, autofit_worksheet_columns, write_headers


# Audit & Lineage Registries
QA_RECORDS: List[Dict[str, Any]] = []


MANUAL_INPUTS_NEEDED: List[Dict[str, Any]] = []


LINEAGE_RECORDS: List[Dict[str, Any]] = []


MATCH_LOG_RECORDS: List[Dict[str, Any]] = []


def log_qa(sheet_name: str, table_title: str, status: str, source_file: str, rows_count: int, missing_cnt: int = 0, low_rel_cnt: int = 0, warnings: str = ""):
    QA_RECORDS.append({
        "Sheet": sheet_name,
        "Table Title": table_title,
        "Status": status,
        "Source File": source_file,
        "Rows": rows_count,
        "Missing Cells": missing_cnt,
        "Low Reliability Cells": low_rel_cnt,
        "Warnings / Notes": warnings
    })


def log_manual_input(section: str, field_name: str, placeholder_value: Any, why_needed: str, benchmark_source: str):
    MANUAL_INPUTS_NEEDED.append({
        "Section": section,
        "Field": field_name,
        "Value / Status": placeholder_value,
        "Reason Needed": why_needed,
        "Benchmark / Source URL": benchmark_source
    })


def log_lineage(sheet_name: str, table_title: str, raw_files: str, columns_used: str, formula_desc: str, data_year: str, retrieval_date: str):
    LINEAGE_RECORDS.append({
        "Sheet": sheet_name,
        "Table Title": table_title,
        "Raw File(s)": raw_files,
        "Exact Columns Used": columns_used,
        "Calculation / Formula": formula_desc,
        "Data Year": data_year,
        "Retrieval Date": retrieval_date
    })


def write_municipality_index_sheet(wb, index_records: List[Dict[str, Any]]):
    ws = wb.create_sheet(title="Municipality_Index")
    ws.views.sheetView[0].showGridLines = True
    
    ws.cell(row=1, column=1, value="Rock County Housing Study — Municipal Profile Index").font = TABLE_TITLE_FONT
    ws.cell(row=2, column=1, value="Click on any municipality name to navigate directly to its detailed profile sheet.").font = SUBTITLE_FONT
    
    headers = [
        "Municipality Name",
        "Type",
        "Sheet Navigation Link",
        "Profile Build Status",
        "Missing Data Cells",
        "Substitute Indicators",
        "Estimated ZIP Cells",
        "Low Reliability Cells"
    ]
    write_headers(ws, 4, headers)
    
    for r_idx, item in enumerate(index_records, start=5):
        s_title = item["sheet_title"]
        m_name = item["muni_name"]
        m_type = item["muni_type"]
        cnts = item["counts"]
        
        ws.cell(row=r_idx, column=1, value=m_name).font = DATA_FONT
        ws.cell(row=r_idx, column=2, value=m_type).font = DATA_FONT
        
        link_cell = ws.cell(row=r_idx, column=3, value=f"{m_name} ({m_type})")
        link_cell.hyperlink = f"#'{s_title}'!A1"
        link_cell.font = Font(name="Calibri", size=10, bold=True, color="0563C1", underline="single")
        
        stat_cell = ws.cell(row=r_idx, column=4, value="COMPLETE")
        stat_cell.font = BOLD_TOTAL_FONT
        stat_cell.fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
        
        ws.cell(row=r_idx, column=5, value=cnts["missing"]).font = DATA_FONT
        ws.cell(row=r_idx, column=6, value=cnts["substitute"]).font = DATA_FONT
        ws.cell(row=r_idx, column=7, value=cnts["estimated"]).font = DATA_FONT
        ws.cell(row=r_idx, column=8, value=cnts["low_rel"]).font = DATA_FONT
        
    autofit_worksheet_columns(ws, 1, 8)
    ws.freeze_panes = "A5"


def write_lineage_sheet(wb):
    ws = wb.create_sheet(title="Lineage")
    ws.views.sheetView[0].showGridLines = True
    
    ws.cell(row=1, column=1, value="Rock County Housing Study — Comprehensive Table Lineage Registry").font = TABLE_TITLE_FONT
    headers = ["Report Sheet", "Table Title", "Raw File(s)", "Exact Columns Used", "Calculation / Formula Description", "Data Year", "Retrieval Date"]
    write_headers(ws, 3, headers)
    
    for r_idx, rec in enumerate(LINEAGE_RECORDS, start=4):
        ws.cell(row=r_idx, column=1, value=rec["Sheet"]).font = DATA_FONT
        ws.cell(row=r_idx, column=2, value=rec["Table Title"]).font = DATA_FONT
        ws.cell(row=r_idx, column=3, value=rec["Raw File(s)"]).font = DATA_FONT
        ws.cell(row=r_idx, column=4, value=rec["Exact Columns Used"]).font = DATA_FONT
        ws.cell(row=r_idx, column=5, value=rec["Calculation / Formula"]).font = DATA_FONT
        ws.cell(row=r_idx, column=6, value=rec["Data Year"]).font = DATA_FONT
        ws.cell(row=r_idx, column=7, value=rec["Retrieval Date"]).font = DATA_FONT
        
    autofit_worksheet_columns(ws, 1, 7)
    ws.freeze_panes = "A4"


def write_qa_report_sheet(wb):
    ws = wb.create_sheet(title="QA_Report")
    ws.views.sheetView[0].showGridLines = True
    
    ws.cell(row=1, column=1, value="Rock County Housing Study — Quality Assurance & Audit Report").font = TABLE_TITLE_FONT
    headers = ["Report Sheet", "Table / Section Title", "Build Status", "Primary Source File", "Rows Built", "Missing Cells", "Low Reliability Cells", "Audit Warnings / Notes"]
    write_headers(ws, 3, headers)
    
    curr_r = 4
    for rec in QA_RECORDS:
        ws.cell(row=curr_r, column=1, value=rec["Sheet"]).font = DATA_FONT
        ws.cell(row=curr_r, column=2, value=rec["Table Title"]).font = DATA_FONT
        
        st_cell = ws.cell(row=curr_r, column=3, value=rec["Status"])
        st_cell.font = BOLD_TOTAL_FONT
        st_cell.fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid") if rec["Status"] == "OK" else YELLOW_LOW_REL_FILL
            
        ws.cell(row=curr_r, column=4, value=rec["Source File"]).font = DATA_FONT
        ws.cell(row=curr_r, column=5, value=rec["Rows"]).font = DATA_FONT
        ws.cell(row=curr_r, column=6, value=rec["Missing Cells"]).font = DATA_FONT
        ws.cell(row=curr_r, column=7, value=rec["Low Reliability Cells"]).font = DATA_FONT
        ws.cell(row=curr_r, column=8, value=rec["Warnings / Notes"]).font = DATA_FONT
        curr_r += 1
        
    curr_r += 2
    ws.cell(row=curr_r, column=1, value="Match_Log: Cross-Dataset Name Normalization Audit").font = TABLE_TITLE_FONT
    curr_r += 1
    headers_match = ["Target Municipality", "Dataset Source", "Resolved Match String", "Match Status"]
    curr_r = write_headers(ws, curr_r, headers_match)
    
    for mrec in MATCH_LOG_RECORDS:
        ws.cell(row=curr_r, column=1, value=mrec["Municipality"]).font = DATA_FONT
        ws.cell(row=curr_r, column=2, value=mrec["Source"]).font = DATA_FONT
        ws.cell(row=curr_r, column=3, value=mrec["Matched Name"]).font = DATA_FONT
        
        stat_c = ws.cell(row=curr_r, column=4, value=mrec["Status"])
        stat_c.font = BOLD_TOTAL_FONT
        stat_c.fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid") if mrec["Status"] == "MATCHED" else GRAY_MISSING_FILL
        curr_r += 1

    autofit_worksheet_columns(ws, 1, 8)
    ws.freeze_panes = "A4"


def write_manual_inputs_sheet(wb):
    ws = wb.create_sheet(title="Manual_Inputs")
    ws.views.sheetView[0].showGridLines = True
    
    ws.cell(row=1, column=1, value="Rock County Housing Study — Manual Inputs Registry").font = TABLE_TITLE_FONT
    headers = ["Report Section", "Field / Variable Name", "Current Config Status", "Reason Manual Input Needed", "Benchmark Reference / Publication URL"]
    write_headers(ws, 3, headers)
    
    for r_idx, rec in enumerate(MANUAL_INPUTS_NEEDED, start=4):
        ws.cell(row=r_idx, column=1, value=rec["Section"]).font = DATA_FONT
        ws.cell(row=r_idx, column=2, value=rec["Field"]).font = DATA_FONT
        ws.cell(row=r_idx, column=3, value=str(rec["Value / Status"])).fill = GRAY_MISSING_FILL
        ws.cell(row=r_idx, column=4, value=rec["Reason Needed"]).font = DATA_FONT
        ws.cell(row=r_idx, column=5, value=rec["Benchmark / Source URL"]).font = DATA_FONT
        
    autofit_worksheet_columns(ws, 1, 5)
    ws.freeze_panes = "A4"
