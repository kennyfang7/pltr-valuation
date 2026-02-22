from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

BASE = Path(".")
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

FORECAST_FILE = OUT / "forecast_scenarios.csv"
if not FORECAST_FILE.exists():
    raise FileNotFoundError("Missing outputs/forecast_scenarios.csv. Run forecast_build.py first.")

forecast = pd.read_csv(FORECAST_FILE)

required = {"scenario", "fiscal_year", "fcf"}
missing = required - set(forecast.columns)
if missing:
    raise ValueError(f"forecast_scenarios.csv missing columns: {sorted(missing)}")

# ----------------------------
# Capital structure inputs (EDIT if needed)
# ----------------------------
NET_CASH = 3_700_000          # THOUSANDS of USD (~$3.7B)
DILUTED_SHARES_M = 2_300      # MILLIONS of shares (2.3B)
UNIT_DIVISOR = 1000.0         # converts (thousands/millions) -> dollars per share

SCENARIOS = ["bear", "base", "bull"]

# ----------------------------
# Sensitivity grids (EDIT if needed)
# ----------------------------
WACC_GRID = np.array([0.06, 0.07, 0.08, 0.09, 0.10, 0.11])
G_GRID    = np.array([0.02, 0.03, 0.04, 0.05])

# ----------------------------
# DCF engine
# ----------------------------
def dcf_value_per_share(df: pd.DataFrame, scenario: str, wacc: float, g: float) -> float:
    """
    Returns intrinsic value per share for a given scenario under (wacc, g).
    Terminal Value: FCF_n * (1+g)/(wacc-g), discounted back to present.
    """
    if wacc <= g:
        return np.nan

    sdf = df[df["scenario"] == scenario].copy()
    sdf = sdf.sort_values("fiscal_year").reset_index(drop=True)
    if sdf.empty:
        return np.nan

    n = len(sdf)
    year_index = np.arange(1, n + 1)
    discount = 1 / (1 + wacc) ** year_index

    pv_fcf = float((sdf["fcf"].values * discount).sum())

    terminal_fcf = float(sdf.iloc[-1]["fcf"])
    terminal_value = terminal_fcf * (1 + g) / (wacc - g)
    pv_terminal = float(terminal_value * discount[-1])

    enterprise_value = pv_fcf + pv_terminal
    equity_value = enterprise_value + NET_CASH

    # Convert to USD per share
    vps = (equity_value / DILUTED_SHARES_M) / UNIT_DIVISOR
    return float(vps)

def build_grid(scenario: str):
    """
    Returns:
      - long: tidy rows with (scenario, wacc, g, value_per_share)
      - grid: pivot table with index=WACC, columns=g, values=value_per_share
    """
    rows = []
    for w in WACC_GRID:
        for gg in G_GRID:
            vps = dcf_value_per_share(forecast, scenario, float(w), float(gg))
            rows.append({"scenario": scenario, "wacc": w, "g": gg, "value_per_share": vps})

    long = pd.DataFrame(rows)
    grid = long.pivot(index="wacc", columns="g", values="value_per_share").sort_index()
    return long, grid

# ----------------------------
# Heatmap plotting
# ----------------------------
def save_heatmap(grid: pd.DataFrame, scenario: str):
    """
    grid: DataFrame index=WACC, columns=g, values=value_per_share (already rounded is fine)
    Saves a PNG heatmap to outputs/.
    """
    mat = grid.values

    fig, ax = plt.subplots()
    im = ax.imshow(mat, aspect="auto", origin="lower", interpolation="nearest")

    ax.set_title(f"DCF Sensitivity Heatmap (Value/Share) — {scenario.upper()}")
    ax.set_xlabel("Terminal Growth (g)")
    ax.set_ylabel("WACC")

    ax.set_xticks(np.arange(len(grid.columns)))
    ax.set_xticklabels([f"{c*100:.1f}%" for c in grid.columns])

    ax.set_yticks(np.arange(len(grid.index)))
    ax.set_yticklabels([f"{i*100:.1f}%" for i in grid.index])

    fig.colorbar(im, ax=ax, label="Implied Value per Share ($)")

    # Cell annotations (optional but useful for paper/appendix)
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            val = mat[r, c]
            if np.isfinite(val):
                ax.text(c, r, f"{val:.1f}", ha="center", va="center", fontsize=8)

    fig.tight_layout()
    outpath = OUT / f"heatmap_sensitivity_{scenario}.png"
    fig.savefig(outpath, dpi=200)
    plt.close(fig)

# ----------------------------
# Run + save
# ----------------------------
all_long = []

for s in SCENARIOS:
    long, grid = build_grid(s)
    all_long.append(long)

    grid_rounded = grid.round(2)

    # Save per-scenario table
    grid_rounded.to_csv(OUT / f"sensitivity_wacc_g_{s}.csv")

    # Print table
    print(f"\n=== SENSITIVITY (WACC x g): {s.upper()} ===")
    print(grid_rounded.to_string())

    # Save heatmap
    save_heatmap(grid_rounded, s)

# Save long-format table for flexible analysis
all_long_df = pd.concat(all_long, ignore_index=True)
all_long_df.to_csv(OUT / "sensitivity_wacc_g_all_long.csv", index=False)

print("\nSaved:")
print(" - outputs/sensitivity_wacc_g_<scenario>.csv (one per scenario)")
print(" - outputs/sensitivity_wacc_g_all_long.csv (tidy long format)")
print(" - outputs/heatmap_sensitivity_<scenario>.png (one per scenario)")
