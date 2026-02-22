from pathlib import Path
import pandas as pd

BASE = Path(".")
CLEAN = BASE / "data_clean"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

# ----------------------------
# Load cleaned data
# ----------------------------
income = pd.read_csv(CLEAN / "income_statement_annual_clean.csv")
cashflow = pd.read_csv(CLEAN / "cash_flow_annual_clean.csv")

# Ensure sorted
income = income.sort_values("fiscal_year").reset_index(drop=True)
cashflow = cashflow.sort_values("fiscal_year").reset_index(drop=True)

# ----------------------------
# Revenue analysis
# ----------------------------
income["revenue_yoy"] = income["revenue_total"].pct_change()
revenue_cagr = (
    income["revenue_total"].iloc[-1] /
    income["revenue_total"].iloc[0]
) ** (1 / (len(income) - 1)) - 1

# ----------------------------
# Margin analysis
# ----------------------------
income["gross_margin"] = income["gross_profit"] / income["revenue_total"]
income["operating_margin"] = (
    income["operating_income"] / income["revenue_total"]
)

# ----------------------------
# SBC analysis
# ----------------------------
if "sbc_total" in income.columns:
    income["sbc_pct_revenue"] = (
        income["sbc_total"] / income["revenue_total"]
    )

# ----------------------------
# Cash flow analysis
# ----------------------------
cashflow["fcf_margin"] = cashflow["fcf"] / cashflow["cfo"].where(
    cashflow["cfo"] != 0, pd.NA
)

# ----------------------------
# Summary tables
# ----------------------------
summary = income[[
    "fiscal_year",
    "revenue_total",
    "revenue_yoy",
    "gross_margin",
    "operating_margin",
]]

if "sbc_pct_revenue" in income.columns:
    summary["sbc_pct_revenue"] = income["sbc_pct_revenue"]

cash_summary = cashflow[[
    "fiscal_year",
    "cfo",
    "capex",
    "fcf",
    "fcf_margin",
]]

# ----------------------------
# Save outputs
# ----------------------------
summary.to_csv(OUT / "historical_income_summary.csv", index=False)
cash_summary.to_csv(OUT / "historical_cashflow_summary.csv", index=False)

print("=== HISTORICAL REVENUE CAGR ===")
print(f"{revenue_cagr:.2%}")

print("\n=== INCOME STATEMENT SUMMARY ===")
print(summary.round(3))

print("\n=== CASH FLOW SUMMARY ===")
print(cash_summary.round(3))
