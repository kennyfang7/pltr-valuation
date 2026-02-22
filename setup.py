from pathlib import Path
import pandas as pd

PROJECT_NAME = "pltr-valuation"

# ----------------------------
# 1) Create folders
# ----------------------------
base = Path(PROJECT_NAME)
folders = ["data_raw", "data_clean", "notebooks", "figures", "outputs"]
for f in folders:
    (base / f).mkdir(parents=True, exist_ok=True)

# ----------------------------
# 2) Define schemas (column headers)
# ----------------------------
schemas = {
    "income_statement_annual.csv": [
        "fiscal_year",
        "revenue_total",
        "revenue_gov",
        "revenue_commercial",
        "cogs",
        "gross_profit",
        "rnd",
        "sales_marketing",
        "gna",
        "sbc_total",
        "operating_income",
        "pretax_income",
        "tax_expense",
        "net_income",
        "diluted_shares_m",
    ],
    "balance_sheet_annual.csv": [
        "fiscal_year",
        "cash_and_equivalents",
        "short_term_investments",
        "total_current_assets",
        "total_assets",
        "accounts_receivable",
        "deferred_revenue_current",
        "deferred_revenue_noncurrent",
        "total_current_liabilities",
        "total_liabilities",
        "total_debt",
        "shareholders_equity",
    ],
    "cash_flow_annual.csv": [
        "fiscal_year",
        "cfo",
        "capex",
        "fcf",
        "depreciation_amortization",
        "sbc",
        "change_in_working_capital",
    ],
    "market_data.csv": [
        "as_of_date",
        "share_price",
        "shares_outstanding_m",
        "diluted_shares_m",
        "market_cap_m",
        "total_debt_m",
        "cash_and_investments_m",
        "enterprise_value_m",
    ],
    "assumptions.csv": [
        "assumption",
        "base",
        "bull",
        "bear",
    ],
}

# ----------------------------
# 3) Write empty template CSVs
# ----------------------------
out_dir = base / "data_raw"
for filename, cols in schemas.items():
    path = out_dir / filename
    if not path.exists():
        pd.DataFrame(columns=cols).to_csv(path, index=False)

print(f"✅ Created project at: {base.resolve()}")
print(f"✅ Templates saved in: {(out_dir).resolve()}")
