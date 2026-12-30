from pathlib import Path
import pandas as pd

from pipeline_config import MANUAL_DOWNLOADS_DIR, PROJECT_DIR, RAW_DATA_DIR

DOWNLOADS_DIR = RAW_DATA_DIR / "downloads"        # cached DOA / ALICE / Realtor files
OUT_FILE = RAW_DATA_DIR / "schema_dump.txt"
SAMPLE_VALUES = 3          # example values shown per column


def describe_columns(df: pd.DataFrame) -> str:
    """One line per column: name, non-null count, first example values."""
    lines = []
    for col in df.columns:
        vals = df[col].dropna().astype(str).head(SAMPLE_VALUES).tolist()
        vals = [v[:40] for v in vals]
        lines.append(f"  - {col!r}: non-null in sample={df[col].notna().sum()}, e.g. {vals}")
    return "\n".join(lines)


def count_csv_rows(path: Path) -> int:
    total = 0
    for chunk in pd.read_csv(path, dtype=str, usecols=[0], chunksize=200_000,
                             low_memory=False, encoding_errors="replace"):
        total += len(chunk)
    return total


def dump_csv(path: Path, out):
    try:
        sample = pd.read_csv(path, dtype=str, nrows=50, low_memory=False,
                             encoding_errors="replace")
        rows = count_csv_rows(path)
        out.write(f"\n=== CSV: {path.name}  ({rows} rows, {len(sample.columns)} cols)\n")
        out.write(f"PATH: {path}\n")
        out.write(f"COLUMNS: {list(sample.columns)}\n")
        out.write(describe_columns(sample) + "\n")
    except Exception as e:
        out.write(f"\n=== CSV: {path.name}  FAILED TO READ: {e}\n")


def dump_excel(path: Path, out):
    """Every sheet: shape, and the first 8 raw rows (header=None) so layout is visible."""
    try:
        sheets = pd.read_excel(path, sheet_name=None, header=None, nrows=60)
        out.write(f"\n=== EXCEL: {path.name}  ({len(sheets)} sheets)\n")
        out.write(f"PATH: {path}\n")
        for name, df in sheets.items():
            out.write(f"\n  --- sheet {name!r}: first 60 rows shape={df.shape}\n")
            out.write(df.head(8).to_string(max_colwidth=25) + "\n")
    except Exception as e:
        out.write(f"\n=== EXCEL: {path.name}  FAILED TO READ: {e}\n")


if __name__ == "__main__":
    print("PROJECT_DIR :", PROJECT_DIR, "| exists:", PROJECT_DIR.exists())
    print("RAW_DATA_DIR:", RAW_DATA_DIR, "| exists:", RAW_DATA_DIR.exists())
    if not RAW_DATA_DIR.exists():
        raise SystemExit("raw_data folder not found. Check PROJECT_DIR at the top of this script.")

    with open(OUT_FILE, "w", encoding="utf-8") as out:
        out.write(f"SCHEMA DUMP\nPROJECT_DIR = {PROJECT_DIR}\n")

        # 1) Processed CSVs in raw_data (not subfolders)
        out.write("\n########## raw_data/*.csv ##########\n")
        csvs = sorted(RAW_DATA_DIR.glob("*.csv"))
        if not csvs:
            out.write("No CSV files found.\n")
        for f in csvs:
            dump_csv(f, out)

        # 2) Excel source files (DOA, ALICE) in downloads and manual folders
        out.write("\n########## Excel source files (DOA / ALICE) ##########\n")
        excel_files = []
        for folder in (DOWNLOADS_DIR, MANUAL_DOWNLOADS_DIR):
            if folder.exists():
                excel_files += [p for p in sorted(folder.glob("*.xls*")) if not p.name.startswith("~$")]
        if not excel_files:
            out.write("No Excel files found.\n")
        for f in excel_files:
            dump_excel(f, out)

    print("Done. Wrote:", OUT_FILE)
    print("CSV files described:", len(csvs), "| Excel files described:", len(excel_files))
