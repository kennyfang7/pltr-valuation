from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path(".")
OUT = BASE / "outputs"

# ----------------------------
# Load forecast scenarios
# ----------------------------
forecast = pd.read_csv(OUT / "forecast_scenarios.csv")

# ----------------------------
# Valuation assumptions (EDIT IF NEEDED)
# ----------------------------
WACC = 0.07              # 8% cost of capital
TERMINAL_GROWTH = 0.05   # 3% perpetual growth

# Balance sheet inputs (from latest filings)
NET_CASH = 3700000       # $mm, cash - debt (adjust if needed)
DILUTED_SHARES = 2300    # million shares outstanding

# ----------------------------
# DCF function
# ----------------------------
def run_dcf(df, scenario):
    df = df[df["scenario"] == scenario].copy()
    df = df.sort_values("fiscal_year").reset_index(drop=True)

    # Discount factors
    df["year_index"] = np.arange(1, len(df) + 1)
    df["discount_factor"] = 1 / (1 + WACC) ** df["year_index"]

    # Present value of forecast FCFs
    df["pv_fcf"] = df["fcf"] * df["discount_factor"]
    pv_fcf_sum = df["pv_fcf"].sum()

    # Terminal value (Gordon Growth)
    terminal_fcf = df.iloc[-1]["fcf"]
    terminal_value = terminal_fcf * (1 + TERMINAL_GROWTH) / (WACC - TERMINAL_GROWTH)
    pv_terminal = terminal_value * df.iloc[-1]["discount_factor"]

    enterprise_value = pv_fcf_sum + pv_terminal
    equity_value = enterprise_value + NET_CASH
    value_per_share = equity_value / DILUTED_SHARES / 1000

    return {
        "scenario": scenario,
        "pv_fcf": pv_fcf_sum,
        "pv_terminal": pv_terminal,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "value_per_share": value_per_share,
    }

# ----------------------------
# Run DCF for all scenarios
# ----------------------------
results = []
for s in ["bear", "base", "bull"]:
    results.append(run_dcf(forecast, s))

valuation = pd.DataFrame(results)

valuation.to_csv(OUT / "dcf_valuation_summary.csv", index=False)

print("\n=== DCF VALUATION SUMMARY ===")
print(valuation.round(2))
