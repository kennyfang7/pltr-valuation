from pathlib import Path
import pandas as pd

BASE = Path(".").resolve()
RAW = BASE / "data_raw"
RAW.mkdir(exist_ok=True)

# Update this filename if yours is different
EXCEL_PATH = RAW / "PLTR_SEC_2019_2024_financials_tidy.xlsx"

# Map Excel sheet -> output CSV name expected by your pipeline
SHEET_TO_CSV = {
    "Income_Annual": "income_statement_annual.csv",
    "CashFlow_Annual": "cash_flow_annual.csv",
    "Balance_Annual": "balance_sheet_annual.csv",
    "SegmentRevenue_Annual": "segments_annual.csv",  # optional but recommended
}

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    # Make columns code-friendly: lowercase, underscores, no weird spaces
    df = df.copy()
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )
    return df

def main():
    if not EXCEL_PATH.exists():
        raise FileNotFoundError(f"Excel file not found at: {EXCEL_PATH}")

    xl = pd.ExcelFile(EXCEL_PATH)

    for sheet, out_csv in SHEET_TO_CSV.items():
        if sheet not in xl.sheet_names:
            print(f"⚠️ Skipping {sheet}: sheet not found in workbook.")
            continue

        df = pd.read_excel(EXCEL_PATH, sheet_name=sheet)

        # Drop fully empty rows
        df = df.dropna(how="all")

        # Normalize column names
        df = normalize_columns(df)

        # Ensure fiscal_year is int if present
        if "fiscal_year" in df.columns:
            df["fiscal_year"] = pd.to_numeric(df["fiscal_year"], errors="coerce")
            df = df.dropna(subset=["fiscal_year"])
            df["fiscal_year"] = df["fiscal_year"].astype(int)
            df = df.sort_values("fiscal_year").reset_index(drop=True)

        # Save as CSV for your existing pipeline
        out_path = RAW / out_csv
        df.to_csv(out_path, index=False)
        print(f"✅ Wrote {out_csv} from sheet '{sheet}' -> {out_path}")

    print("\nNext: run your validator/cleaner:")
    print("  python validate_and_clean.py")

if __name__ == "__main__":
    main()
