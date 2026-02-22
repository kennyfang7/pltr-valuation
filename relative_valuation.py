from pathlib import Path
import pandas as pd
import numpy as np

try:
    import yfinance as yf
except ImportError:
    raise SystemExit("Missing yfinance. Install: pip install yfinance")

BASE = Path(".")
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

# ----------------------------
# 1) Choose comps
# ----------------------------
PEERS = {
    "PLTR": "Palantir",
    "SNOW": "Snowflake",
    "DDOG": "Datadog",
    "NOW": "ServiceNow",
    "CRM":  "Salesforce",
    "MDB":  "MongoDB",
    "AI":   "C3.ai",
}

# ----------------------------
# 2) Helper to safely get fields from yfinance.info
# ----------------------------
def safe_get(d, key):
    v = d.get(key, None)
    if v is None:
        return np.nan
    try:
        return float(v)
    except Exception:
        return np.nan

def fetch_snapshot(ticker: str) -> dict:
    t = yf.Ticker(ticker)
    info = t.info  # note: yfinance fields can be missing depending on ticker / region

    # Market data
    price = safe_get(info, "regularMarketPrice")
    mkt_cap = safe_get(info, "marketCap")
    ev = safe_get(info, "enterpriseValue")

    # Fundamentals (typically TTM where available)
    revenue_ttm = safe_get(info, "totalRevenue")
    ebitda_ttm = safe_get(info, "ebitda")
    pe_ttm = safe_get(info, "trailingPE")

    # Shares (useful if you later want implied price cross-check)
    shares_out = safe_get(info, "sharesOutstanding")

    # Multiples
    ev_rev = ev / revenue_ttm if (np.isfinite(ev) and np.isfinite(revenue_ttm) and revenue_ttm != 0) else np.nan
    ev_ebitda = ev / ebitda_ttm if (np.isfinite(ev) and np.isfinite(ebitda_ttm) and ebitda_ttm != 0) else np.nan

    return {
        "ticker": ticker,
        "name": PEERS.get(ticker, ticker),
        "price": price,
        "market_cap": mkt_cap,
        "enterprise_value": ev,
        "revenue_ttm": revenue_ttm,
        "ebitda_ttm": ebitda_ttm,
        "trailing_pe": pe_ttm,
        "ev_to_revenue": ev_rev,
        "ev_to_ebitda": ev_ebitda,
        "shares_outstanding": shares_out,
    }

# ----------------------------
# 3) Build comp table
# ----------------------------
rows = [fetch_snapshot(t) for t in PEERS.keys()]
df = pd.DataFrame(rows)

# Clean: keep only peers with EV/Revenue available
df_clean = df.dropna(subset=["ev_to_revenue"]).copy()

# Summary stats (exclude PLTR when computing peer medians)
peer_only = df_clean[df_clean["ticker"] != "PLTR"].copy()
peer_median_evrev = peer_only["ev_to_revenue"].median()
peer_p25_evrev = peer_only["ev_to_revenue"].quantile(0.25)
peer_p75_evrev = peer_only["ev_to_revenue"].quantile(0.75)

# ----------------------------
# 4) Implied PLTR value using peer EV/Revenue
# ----------------------------
pltr = df_clean[df_clean["ticker"] == "PLTR"].iloc[0]
pltr_rev = pltr["revenue_ttm"]
pltr_ev = pltr["enterprise_value"]
pltr_price = pltr["price"]

# You should align net cash + shares with your DCF assumptions if you want consistency
NET_CASH = 3_700_000_000  # USD (edit to your chosen date)
SHARES = 2_300_000_000    # shares (edit)

def implied_price(evrev_multiple: float) -> float:
    implied_ev = evrev_multiple * pltr_rev
    implied_equity = implied_ev + NET_CASH
    return implied_equity / SHARES

implied_base = implied_price(peer_median_evrev)
implied_low = implied_price(peer_p25_evrev)
implied_high = implied_price(peer_p75_evrev)

# ----------------------------
# 5) Save outputs
# ----------------------------
df.to_csv(OUT / "relative_valuation_comps_raw.csv", index=False)
df_clean.to_csv(OUT / "relative_valuation_comps_clean.csv", index=False)

summary = pd.DataFrame([{
    "peer_median_ev_to_revenue": peer_median_evrev,
    "peer_p25_ev_to_revenue": peer_p25_evrev,
    "peer_p75_ev_to_revenue": peer_p75_evrev,
    "pltr_price_now": pltr_price,
    "pltr_ev_to_revenue_now": pltr["ev_to_revenue"],
    "implied_price_using_peer_p25": implied_low,
    "implied_price_using_peer_median": implied_base,
    "implied_price_using_peer_p75": implied_high,
}])
summary.to_csv(OUT / "relative_valuation_summary.csv", index=False)

# ----------------------------
# Pretty console output (TRANSPOSED)
# ----------------------------
pretty = summary.copy()

pretty = pretty.rename(columns={
    "peer_median_ev_to_revenue": "Peer Median EV / Revenue",
    "peer_p25_ev_to_revenue": "Peer 25th %ile EV / Revenue",
    "peer_p75_ev_to_revenue": "Peer 75th %ile EV / Revenue",
    "pltr_price_now": "PLTR Current Share Price",
    "pltr_ev_to_revenue_now": "PLTR Current EV / Revenue",
    "implied_price_using_peer_p25": "Implied Price (25th %ile)",
    "implied_price_using_peer_median": "Implied Price (Median)",
    "implied_price_using_peer_p75": "Implied Price (75th %ile)",
})

# Transpose so metrics are rows (Y-axis)
pretty_t = pretty.round(2).T
pretty_t.columns = ["Value"]

print("\n=== RELATIVE VALUATION SUMMARY (EV / Revenue) ===\n")
print(pretty_t.to_string())

