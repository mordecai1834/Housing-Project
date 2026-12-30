import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Any, Set
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from report.loaders import logger


# OpenPyXL Styles & Color Palette
NAVY_HEADER_FILL = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")


HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")


TABLE_TITLE_FONT = Font(name="Calibri", size=12, bold=True, color="1B365D")


SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="333333")


FOOTNOTE_FONT = Font(name="Calibri", size=9, italic=True, color="444444")


DATA_FONT = Font(name="Calibri", size=10, bold=False, color="000000")


BOLD_TOTAL_FONT = Font(name="Calibri", size=10, bold=True, color="000000")


GRAY_MISSING_FILL = PatternFill(start_color="EFEFEF", end_color="EFEFEF", fill_type="solid")


GRAY_MISSING_FONT = Font(name="Calibri", size=10, italic=True, color="777777")


YELLOW_LOW_REL_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")


ZEBRA_ROW_FILL = PatternFill(start_color="F9FAFB", end_color="F9FAFB", fill_type="solid")


THIN_BORDER_SIDE = Side(border_style="thin", color="D3D3D3")


THIN_BORDER = Border(left=THIN_BORDER_SIDE, right=THIN_BORDER_SIDE, top=THIN_BORDER_SIDE, bottom=THIN_BORDER_SIDE)


TOTAL_TOP_SIDE = Side(border_style="thin", color="1B365D")


TOTAL_BOTTOM_SIDE = Side(border_style="double", color="1B365D")


TOTAL_BORDER = Border(left=THIN_BORDER_SIDE, right=THIN_BORDER_SIDE, top=TOTAL_TOP_SIDE, bottom=TOTAL_BOTTOM_SIDE)


# Number Formats
FMT_CURRENCY = "$#,##0"


FMT_PERCENT = "0.0%"


FMT_NUMBER = "#,##0"


FMT_DECIMAL = "0.00"


def write_table_title(ws, start_row: int, title: str, subtitle: Optional[str] = None) -> int:
    ws.cell(row=start_row, column=1, value=title).font = TABLE_TITLE_FONT
    curr = start_row + 1
    if subtitle:
        ws.cell(row=curr, column=1, value=subtitle).font = SUBTITLE_FONT
        curr += 1
    return curr


def write_headers(ws, row_idx: int, headers: List[str], start_col: int = 1) -> int:
    for c_idx, h in enumerate(headers, start=start_col):
        cell = ws.cell(row=row_idx, column=c_idx, value=h)
        cell.fill = NAVY_HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 28
    return row_idx + 1


def write_footnote_block(ws, start_row: int, source_str: str, retrieval_str: str, notes_str: str) -> int:
    r = start_row
    ws.cell(row=r, column=1, value=f"Source: {source_str}").font = FOOTNOTE_FONT
    r += 1
    ws.cell(row=r, column=1, value=f"Retrieval: {retrieval_str}").font = FOOTNOTE_FONT
    r += 1
    ws.cell(row=r, column=1, value=f"Notes: {notes_str}").font = FOOTNOTE_FONT
    return r + 2


def apply_cell_format(cell, value: Any, fmt: Optional[str] = None, is_missing: bool = False, is_low_rel: bool = False, is_total: bool = False, is_bold: bool = False):
    cell.border = TOTAL_BORDER if is_total else THIN_BORDER
    cell.font = BOLD_TOTAL_FONT if (is_total or is_bold) else DATA_FONT
    
    if is_missing or str(value).startswith("MISSING"):
        cell.value = str(value)
        cell.fill = GRAY_MISSING_FILL
        cell.font = GRAY_MISSING_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        return
        
    if is_low_rel:
        cell.fill = YELLOW_LOW_REL_FILL
        
    cell.value = value
    if fmt and isinstance(value, (int, float)):
        cell.number_format = fmt
        cell.alignment = Alignment(horizontal="right", vertical="center")
    elif isinstance(value, (int, float)):
        cell.number_format = FMT_NUMBER
        cell.alignment = Alignment(horizontal="right", vertical="center")
    elif str(value).startswith("="):
        if fmt:
            cell.number_format = fmt
        cell.alignment = Alignment(horizontal="right", vertical="center")
    else:
        cell.alignment = Alignment(horizontal="left", vertical="center")


def safe_save_workbook(wb, path: Path) -> Path:
    """Save the workbook; if the file is locked (e.g. open in Excel), save a timestamped copy."""
    try:
        wb.save(path)
        return path
    except PermissionError:
        alt_path = path.with_name(f"{path.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{path.suffix}")
        logger.warning(f"File {path.name} is locked (open in Excel?). Saving to fallback: {alt_path.name}")
        wb.save(alt_path)
        return alt_path


def autofit_worksheet_columns(ws, min_col: int = 1, max_col: int = 15):
    """
    Computes column widths ONLY from table header rows, subheaders, and data rows.
    Skips rows starting with 'Source:', 'Retrieval:', 'Notes:', 'Table', 'Part', or section headings.
    Caps Column A at 35 characters so footnote strings overflow naturally across empty cells.
    """
    for col in range(min_col, max_col + 1):
        col_letter = get_column_letter(col)
        max_len = 0
        for row in range(1, ws.max_row + 1):
            val = ws.cell(row=row, column=col).value
            if val is not None:
                str_v = str(val).strip()
                if any(str_v.startswith(prefix) for prefix in ("Source:", "Retrieval:", "Notes:", "Table", "Part", "Section")):
                    continue
                max_len = max(max_len, len(str_v))
        if col == 1:
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 35)
        else:
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)


def sanitize_sheet_title(m_name: str, m_type: str, used_titles: Set[str]) -> str:
    clean_base = re.sub(r"\b(city|village|town)\b", "", m_name, flags=re.IGNORECASE).strip()
    type_tag = f"({m_type.lower()})" if m_type else ""
    cand = f"{clean_base} {type_tag}".strip()
    cand = re.sub(r"[\[\]:*?/\\]", "", cand)[:31].strip()
    
    if cand not in used_titles:
        used_titles.add(cand)
        return cand
        
    n = 2
    while f"{cand[:28]}_{n}" in used_titles:
        n += 1
    final_title = f"{cand[:28]}_{n}"
    used_titles.add(final_title)
    return final_title
