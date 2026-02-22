from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path(".")
CLEAN = BASE / "data_clean"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

# ----------------------------
# Load cleaned historical data
# ----------------------------
income = pd.read_csv(CLEAN / "income_statement_annual_clean.csv")
cash = pd.read_csv(CLEAN / "cash_flow_annual_clean.csv")

income = income.sort_values("fiscal_year").reset_index(drop=True)
cash = cash.sort_values("fiscal_year").reset_index(drop=True)

# Merge revenue + operating income + fcf on fiscal_year
hist = pd.merge(
    income[["fiscal_year", "revenue_total", "operating_income"]],
    cash[["fiscal_year", "fcf"]],
    on="fiscal_year",
    how="inner"
).sort_values("fiscal_year").reset_index(drop=True)

# Derived historical metrics used for anchoring assumptions
hist["operating_margin"] = hist["operating_income"] / hist["revenue_total"]
hist["fcf_margin_rev"] = hist["fcf"] / hist["revenue_total"]  # FCF as % of revenue

last_year = int(hist["fiscal_year"].max())
last_rev = float(hist.loc[hist["fiscal_year"] == last_year, "revenue_total"].iloc[0])
last_op_margin = float(hist.loc[hist["fiscal_year"] == last_year, "operating_margin"].iloc[0])
last_fcf_margin = float(hist.loc[hist["fiscal_year"] == last_year, "fcf_margin_rev"].iloc[0])

print("=== HISTORICAL ANCHORS (LATEST YEAR) ===")
print(f"Last year: {last_year}")
print(f"Revenue: {last_rev:,.0f}")
print(f"Operating margin: {last_op_margin:.2%}")
print(f"FCF margin (FCF/Revenue): {last_fcf_margin:.2%}")

# ----------------------------
# Forecast setup (EDIT THESE)
# ----------------------------
forecast_years = list(range(last_year + 1, last_year + 6))  # 5-year explicit forecast

SCENARIOS = {
    "bear": {
        "rev_growth": [0.18, 0.15, 0.12, 0.10, 0.08],
        "op_margin": [0.11, 0.12, 0.13, 0.14, 0.15],
        "fcf_margin": [0.16, 0.17, 0.18, 0.19, 0.20],
    },
    "base": {
        "rev_growth": [0.24, 0.21, 0.18, 0.15, 0.13],
        "op_margin": [0.12, 0.14, 0.16, 0.18, 0.20],
        "fcf_margin": [0.18, 0.20, 0.21, 0.22, 0.23],
    },
    "bull": {
        "rev_growth": [0.28, 0.25, 0.22, 0.19, 0.17],
        "op_margin": [0.14, 0.17, 0.20, 0.22, 0.24],
        "fcf_margin": [0.20, 0.22, 0.24, 0.25, 0.26],
    }
}


# ----------------------------
# Build forecast
# ----------------------------
rows = []

for scenario, params in SCENARIOS.items():
    rev = last_rev

    for i, y in enumerate(forecast_years):
        g = params["rev_growth"][i]
        rev = rev * (1 + g)

        op_margin = params["op_margin"][i]
        operating_income = rev * op_margin

        fcf_margin = params["fcf_margin"][i]
        fcf = rev * fcf_margin

        rows.append({
            "scenario": scenario,
            "fiscal_year": y,
            "revenue_total": rev,
            "revenue_growth": g,
            "operating_margin": op_margin,
            "operating_income": operating_income,
            "fcf_margin_rev": fcf_margin,
            "fcf": fcf,
        })

forecast = pd.DataFrame(rows)
forecast.to_csv(OUT / "forecast_scenarios.csv", index=False)

# Print each scenario as its own block (readable)
for s in ["bear", "base", "bull"]:
    print(f"\n=== FORECAST: {s.upper()} ===")
    block = forecast.loc[forecast["scenario"] == s, 
                         ["fiscal_year", "revenue_total", "revenue_growth", "operating_margin", "fcf_margin_rev", "fcf"]]
    print(block.round(3).to_string(index=False))


hist.to_csv(OUT / "historical_for_forecast.csv", index=False)

print("\n✅ Saved:")
print(f" - {OUT / 'forecast_base.csv'}")
print(f" - {OUT / 'historical_for_forecast.csv'}")

print("\n=== FORECAST (BASE) ===")
print(forecast[["fiscal_year", "revenue_total", "revenue_growth", "operating_margin", "fcf_margin_rev"]].round(3))
