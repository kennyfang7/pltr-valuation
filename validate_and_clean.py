from pathlib import Path
import pandas as pd

BASE = Path(".").resolve()
RAW = BASE / "data_raw"
CLEAN = BASE / "data_clean"
CLEAN.mkdir(exist_ok=True)

FILES = {
    "income": RAW / "income_statement_annual.csv",
    "balance": RAW / "balance_sheet_annual.csv",
    "cashflow": RAW / "cash_flow_annual.csv",
}

REQUIRED_COLS = {
    "income": {"fiscal_year", "revenue_total", "cogs"},
    "balance": {"fiscal_year", "cash_and_equivalents", "total_assets"},
    "cashflow": {"fiscal_year", "cfo", "capex"},
}

def read_csv_safe(path: Path, name: str) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")
    df = pd.read_csv(path)
    if df.empty:
        print(f"⚠️ {name} is empty: {path.name} (fill it in and rerun)")
    return df

def ensure_required(df: pd.DataFrame, required: set, name: str):
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{name} missing required columns: {sorted(missing)}")

def coerce_year(df: pd.DataFrame) -> pd.DataFrame:
    if "fiscal_year" in df.columns:
        df["fiscal_year"] = pd.to_numeric(df["fiscal_year"], errors="coerce").astype("Int64")
        df = df.dropna(subset=["fiscal_year"]).copy()
        df["fiscal_year"] = df["fiscal_year"].astype(int)
        df = df.sort_values("fiscal_year").reset_index(drop=True)
    return df

def compute_income_fields(df: pd.DataFrame) -> pd.DataFrame:
    # gross_profit if missing or blank
    if "gross_profit" not in df.columns:
        df["gross_profit"] = df["revenue_total"] - df["cogs"]
    else:
        # fill NaNs only
        df["gross_profit"] = df["gross_profit"].fillna(df["revenue_total"] - df["cogs"])

    df["gross_margin"] = df["gross_profit"] / df["revenue_total"]

    if "operating_income" in df.columns:
        df["operating_margin"] = df["operating_income"] / df["revenue_total"]

    if "sbc_total" in df.columns:
        df["sbc_pct_revenue"] = df["sbc_total"] / df["revenue_total"]

    df["revenue_yoy"] = df["revenue_total"].pct_change()
    return df

def compute_cashflow_fields(df: pd.DataFrame) -> pd.DataFrame:
    # capex should be positive spending (as we specified). If user enters negative, flip it.
    if (df["capex"] < 0).any():
        print("⚠️ Detected negative capex values. Converting capex to positive spend.")
        df["capex"] = df["capex"].abs()

    if "fcf" not in df.columns:
        df["fcf"] = df["cfo"] - df["capex"]
    else:
        df["fcf"] = df["fcf"].fillna(df["cfo"] - df["capex"])

    df["fcf_margin"] = df["fcf"] / df["cfo"].where(df["cfo"] != 0, pd.NA)
    return df

def years_set(df: pd.DataFrame) -> set:
    return set(df["fiscal_year"].dropna().astype(int).tolist()) if "fiscal_year" in df.columns else set()

def main():
    income = read_csv_safe(FILES["income"], "income")
    balance = read_csv_safe(FILES["balance"], "balance")
    cashflow = read_csv_safe(FILES["cashflow"], "cashflow")

    ensure_required(income, REQUIRED_COLS["income"], "income_statement_annual.csv")
    ensure_required(balance, REQUIRED_COLS["balance"], "balance_sheet_annual.csv")
    ensure_required(cashflow, REQUIRED_COLS["cashflow"], "cash_flow_annual.csv")

    income = coerce_year(income)
    balance = coerce_year(balance)
    cashflow = coerce_year(cashflow)

    # Year consistency check
    y_income, y_balance, y_cash = years_set(income), years_set(balance), years_set(cashflow)
    common_years = y_income & y_balance & y_cash
    all_years = y_income | y_balance | y_cash

    print("\n=== YEAR COVERAGE REPORT ===")
    print(f"Income years:   {sorted(y_income)}")
    print(f"Balance years:  {sorted(y_balance)}")
    print(f"Cashflow years: {sorted(y_cash)}")
    print(f"Common years:   {sorted(common_years)}")
    missing_map = {
        "income_missing": sorted(all_years - y_income),
        "balance_missing": sorted(all_years - y_balance),
        "cashflow_missing": sorted(all_years - y_cash),
    }
    for k, v in missing_map.items():
        if v:
            print(f"⚠️ {k}: {v}")

    # Compute derived fields
    if not income.empty:
        income = compute_income_fields(income)
    if not cashflow.empty:
        cashflow = compute_cashflow_fields(cashflow)

    # Save cleaned
    income.to_csv(CLEAN / "income_statement_annual_clean.csv", index=False)
    balance.to_csv(CLEAN / "balance_sheet_annual_clean.csv", index=False)
    cashflow.to_csv(CLEAN / "cash_flow_annual_clean.csv", index=False)

    print("\n✅ Saved cleaned files to data_clean/:")
    print(" - income_statement_annual_clean.csv")
    print(" - balance_sheet_annual_clean.csv")
    print(" - cash_flow_annual_clean.csv")

    # Quick summary (if data exists)
    if not income.empty:
        last = income.iloc[-1]
        print("\n=== QUICK SNAPSHOT (LATEST YEAR IN INCOME) ===")
        print(f"Year: {int(last['fiscal_year'])}")
        print(f"Revenue: {last['revenue_total']}")
        print(f"Gross margin: {float(last['gross_margin']):.2%}")

if __name__ == "__main__":
    main()
