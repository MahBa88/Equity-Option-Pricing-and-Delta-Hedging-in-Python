#!/usr/bin/env python
"""
main.py
═══════════════════════════════════════════════════════════════════════════════
Equity Derivatives Analytics
Black-Scholes Pricing · Greeks · Delta Hedging
═══════════════════════════════════════════════════════════════════════════════

Workflow
────────
  1. Download / generate price data
  2. Compute log returns and rolling volatility
  3. Define option (strike, maturity, rate)
  4. Compute daily option prices and Greeks
  5. Run delta hedge simulation
  6. Save CSV outputs
  7. Generate and save all charts
  8. Print summary
"""

import os
import sys
import numpy as np
import pandas as pd

# ── path setup ─────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC  = os.path.join(ROOT, "src")
sys.path.insert(0, SRC)
sys.path.insert(0, ROOT)

# ── project imports ────────────────────────────────────────────────────────────
from config import (
    TICKER, START_DATE, END_DATE,
    OPTION_TYPE, POSITION, RISK_FREE,
    MATURITY_DAYS, VOL_WINDOW,
    CONTRACT_SIZE, NUM_CONTRACTS,
    REBALANCE_PERIOD, CLOSE_AT_EXPIRY,
    DATA_PATH, OUT_DIR, FIG_DIR, HEDGE_REBAL
)
from data_loader  import download_price_data, compute_log_returns, save_data
from volatility   import rolling_volatility
from black_scholes import bs_call_pricer, bs_put_pricer
from greeks       import delta, gamma, theta, vega, rho
from hedging      import delta_hedging
from plots        import (plot_stock_price, plot_option_price, plot_volatility,
                          plot_greeks, plot_hedged_pnl, plot_unhedged_pnl)


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════

def ensure_dirs() -> None:
    for d in ["data", OUT_DIR, FIG_DIR]:
        os.makedirs(d, exist_ok=True)


def trading_days_to_years(n: int, trading_days: int = 252) -> float:
    return n / trading_days


def section(title: str) -> None:
    print(f"\n{'─'*55}")
    print(f"  {title}")
    print(f"{'─'*55}")


# ══════════════════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    ensure_dirs()

    print(f"\n{'═'*55}")
    print(f"  Equity Derivatives Analytics")
    print(f"  {TICKER}  |  {OPTION_TYPE.upper()}  |  "
          f"{'LONG' if POSITION == 1 else 'SHORT'}")
    print(f"{'═'*55}")

    # ── Step 1: Price data ─────────────────────────────────────────────────────
    section("Step 1 · Download price data")
    df = download_price_data(TICKER, START_DATE, END_DATE)
    df = compute_log_returns(df)
    save_data(df, DATA_PATH)

    # ── Step 2: Rolling volatility ─────────────────────────────────────────────
    section("Step 2 · Rolling volatility")
    vol_col = f"vol{VOL_WINDOW}"
    df = rolling_volatility(df, window=VOL_WINDOW)
    vol_stats = df[vol_col].dropna() * 100
    print(f"  Window : {VOL_WINDOW} days")
    print(f"  Mean   : {vol_stats.mean():.2f}%")
    print(f"  Min    : {vol_stats.min():.2f}%")
    print(f"  Max    : {vol_stats.max():.2f}%")

    # ── Step 3: Define option ──────────────────────────────────────────────────
    section("Step 3 · Option parameters")

    # Use the last MATURITY_DAYS rows that have a valid vol estimate
    df_clean  = df.dropna(subset=[vol_col]).copy()
    df_option = df_clean.iloc[-MATURITY_DAYS:].copy()
    
    n   = len(df_option)
    K   = round(df_option["close"].iloc[0], 2)   # ATM strike at inception

    # Time-to-maturity in years: decreases from T to ~0 over the window
    df_option["T"] = [trading_days_to_years(max(n - i, 0)) for i in range(n)]

    price_fn = bs_call_pricer if OPTION_TYPE == "call" else bs_put_pricer

    total_units      = CONTRACT_SIZE * NUM_CONTRACTS
    inception_row    = df_option.iloc[0]
    inception_price  = price_fn(inception_row["close"], K,
                                inception_row["T"], RISK_FREE,
                                inception_row[vol_col])

    position_label = "Long" if POSITION == 1 else "Short"
    print(f"  Ticker            : {TICKER}")
    print(f"  Option type       : {OPTION_TYPE.upper()}")
    print(f"  Position          : {position_label}")
    print(f"  Strike (K)        : ${K:.2f}")
    print(f"  Maturity          : {MATURITY_DAYS} trading days")
    print(f"  Risk-free rate    : {RISK_FREE*100:.1f}%")
    print(f"  Contract size     : {CONTRACT_SIZE} shares")
    print(f"  Num contracts     : {NUM_CONTRACTS}")
    print(f"  Per-share price   : ${inception_price:.4f}")
    print(f"  Total premium     : ${inception_price * total_units:,.2f}")

    # ── Step 4: Daily option prices and Greeks ─────────────────────────────────
    section("Step 4 · Option prices and Greeks")

    records = []
    for _, row in df_option.iterrows():
        S     = row["close"]
        sigma = row[vol_col]
        T     = row["T"]

        if pd.isna(sigma) or sigma <= 0 or T <= 0:
            records.append({k: np.nan for k in
                            ["option_price","delta","gamma","vega","theta","rho"]})
            continue

        records.append({
            "option_price" : price_fn(S, K, T, RISK_FREE, sigma),
            "delta"        : delta(S, K, T, RISK_FREE, sigma, OPTION_TYPE),
            "gamma"        : gamma(S, K, T, RISK_FREE, sigma),
            "vega"         : vega(S, K, T, RISK_FREE, sigma),
            "theta"        : theta(S, K, T, RISK_FREE, sigma, OPTION_TYPE),
            "rho"          : rho(S, K, T, RISK_FREE, sigma, OPTION_TYPE),
        })

    greeks_df = pd.DataFrame(records, index=df_option.index)
    df_option = pd.concat([df_option, greeks_df], axis=1)

    out_cols = ["open","close","log_return", vol_col, "T",
                "option_price","delta","gamma","vega","theta","rho"]
    df_option[out_cols].to_csv(f"{OUT_DIR}/option_prices.csv")
    print(f"  Saved: {OUT_DIR}/option_prices.csv")

    # ── Step 5: Delta hedge simulation ────────────────────────────────────────
    section("Step 5 · Delta hedge simulation")

    df_hedge_input = df_option.dropna(subset=["option_price","delta"]).copy()

    results_df, full_df = delta_hedging(
        df         = df_hedge_input,
        K          = K,
        r          = RISK_FREE,
        option_type= OPTION_TYPE,
        position   = POSITION,
        hedge_rebal= HEDGE_REBAL,  # use next day's open price for rebalancing
        close_at_expiry= CLOSE_AT_EXPIRY
    )

    full_df.to_csv(f"{OUT_DIR}/hedge_pnl.csv")
    print(f"  Saved: {OUT_DIR}/hedge_pnl.csv")

    # ── Step 6: Charts ────────────────────────────────────────────────────────
    section("Step 6 · Generating charts")

    plot_stock_price(
        df_option,
        save_path=f"{FIG_DIR}/1_stock_price.png")

    plot_option_price(
        df_option,
        save_path=f"{FIG_DIR}/2_option_price.png")

    plot_volatility(
        df_option, vol_col=vol_col,
        save_path=f"{FIG_DIR}/3_volatility.png")

    plot_greeks(
        df_option,
        save_path=f"{FIG_DIR}/4_greeks.png")

    plot_hedged_pnl(
        full_df,
        save_path=f"{FIG_DIR}/5_hedged_pnl.png")

    plot_unhedged_pnl(
        full_df,
        save_path=f"{FIG_DIR}/6_unhedged_pnl.png")

    # ── Step 7: Summary ───────────────────────────────────────────────────────
    section("Step 7 · Summary")

    valid = full_df.dropna(subset=["total_hedged_pnl"])

    inception_ps = df_option["option_price"].iloc[0]
    expiry_ps    = df_option["option_price"].iloc[-1]

    print(f"\n  Option")
    print(f"    Per-share at inception   : ${inception_ps:.4f}")
    print(f"    Per-share at expiry      : ${expiry_ps:.4f}")
    print(f"    Total premium            : ${inception_ps * total_units:,.2f}")
    print(f"    Total expiry value       : ${expiry_ps   * total_units:,.2f}")

    if len(valid):
        fin_hedged   = valid["total_hedged_pnl"].iloc[-1]
        fin_unhedged = valid["total_unhedged_pnl"].iloc[-1]
        best         = valid["total_hedged_pnl"].max()
        worst        = valid["total_hedged_pnl"].min()
        print(f"\n  PnL  (position = {position_label}, {NUM_CONTRACTS} contract(s))")
        print(f"    Final hedged PnL         : ${fin_hedged:,.2f}")
        print(f"    Final unhedged PnL       : ${fin_unhedged:,.2f}")
        print(f"    Best hedged PnL          : ${best:,.2f}")
        print(f"    Worst hedged PnL         : ${worst:,.2f}")

    print(f"\n{'═'*55}")
    print(f"  Outputs  →  {OUT_DIR}/")
    print(f"  Figures  →  {FIG_DIR}/")
    print(f"{'═'*55}\n")


if __name__ == "__main__":
    main()
