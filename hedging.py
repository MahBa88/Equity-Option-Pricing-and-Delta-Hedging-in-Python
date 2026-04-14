"""
hedging.py
─────────────────────────────────────────────────────────────
Simulate delta hedging for a long or short option position.

The function expects a DataFrame that already contains 'close',
'option_price', and 'delta' columns (computed in main before calling this).

Interest accrual
────────────────
Cash earns (or pays) the risk-free rate continuously between rebalances:
    cash_t = cash_{t-1} * exp(r * rebalance_period / 365)
This is applied at the START of each period (before the trade).

PnL decomposition (every day except expiry)
────────────────────────────────────────────
  option_pnl         = position * (option_mtm - option_cost)
  hedge_pnl          = hedge_value + cash           ← hedge leg only; starts at 0
  total_hedged_pnl   = option_pnl + hedge_pnl
  total_unhedged_pnl = option_pnl

At expiry (close_at_expiry=True)
─────────────────────────────────
  1. Buy back all hedge shares at final stock price → cash absorbs this
  2. Option settles to intrinsic value (not BS mark)
  3. Intrinsic value is added to cash → total cash is the all-in result
─────────────────────────────────────────────────────────────1
"""

import sys
import os
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import CONTRACT_SIZE, NUM_CONTRACTS, REBALANCE_PERIOD, CLOSE_AT_EXPIRY


def delta_hedging(
    df: pd.DataFrame,
    K: float,
    r: float,
    option_type: str = "call",
    position: int = 1,
    contract: int = CONTRACT_SIZE,
    num_contracts: int = NUM_CONTRACTS,
    rebalance_period: int = REBALANCE_PERIOD,
    close_at_expiry: bool = CLOSE_AT_EXPIRY,
    hedge_rebal: str = "ideal"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Simulate a delta-hedged option position.

    Parameters
    ----------
    df               : DataFrame with columns [close, option_price, delta]
    K                : Strike price
    r                : Annualised continuously-compounded risk-free rate
    option_type      : 'call' or 'put'
    position         : +1 long, -1 short
    contract         : Shares per contract (default from config)
    num_contracts    : Number of contracts (default from config)
    rebalance_period : Calendar days between rebalances (default from config)
    close_at_expiry  : If True, settle to intrinsic; else settle to BS mark
    hedge_rebal      : 'ideal' (rebalance using close price on the same day) or 'real' (rebalance using open price of the next day)

    Returns
    -------
    (results_df, full_df)
      results_df : PnL columns only, indexed like df
      full_df    : df with PnL columns appended
    """
    if option_type not in {"call", "put"}:
        raise ValueError("option_type must be 'call' or 'put'")
    if position not in (1, -1):
        raise ValueError("position must be +1 (long) or -1 (short)")

    required = {"open", "close", "option_price", "delta"}
    missing  = required - set(df.columns)
    if missing:
        raise ValueError(f"df is missing required columns: {sorted(missing)}")

    total_units = contract * num_contracts   # total shares covered

    cash          = 0.0
    hedge_shares  = 0.0
    option_cost   = None
    results       = []
    n             = len(df)

    for i, (date, row) in enumerate(df.iterrows()):
        if hedge_rebal == "ideal":
            S = row["close"]
        else:  # 'real' rebalance uses next day's open price, so we skip the last day
            if i == n - 1:
                S = row["close"]  # no next day, so use close price
            else:
                S = df.iloc[i + 1]["open"]
        OP     = row["option_price"]
        dlt    = row["delta"]

        # ── Interest accrual on cash balance ─────────────────────────────────
        # Accrues before the trade on day i (matches Hull's weekly convention).
        # On i=0 cash=0 so this is a no-op, but the logic is correct for all i.
        if i > 0:
            days_passed = (date - df.index[i-1]).days
            cash *= np.exp(r * days_passed / 365)

        # ── Mark-to-market option value (scaled by position and size) ─────────
        option_mtm = position * OP * total_units

        if i == 0:
            option_cost = option_mtm   # baseline for option PnL
        
        if i < n - 1:
            # ── Rebalance hedge shares ────────────────────────────────────────────
            target_shares  = -position * dlt * total_units
            shares_to_trade = target_shares - hedge_shares
            cash           -= shares_to_trade * S   # buy costs cash; sell earns cash
            hedge_shares    = target_shares

            # ── Interim PnL (all days except expiry) ─────────────────────────────
            hedge_value        = hedge_shares * S
            option_pnl         = option_mtm - option_cost
            hedge_pnl          = hedge_value + cash   # starts at 0 on day 0 ✓
            total_hedged_pnl   = option_pnl + hedge_pnl
            total_unhedged_pnl = option_pnl

        # ── Expiry: close all positions ───────────────────────────────────────
        if i == n - 1:
            # 1. Buy back hedge shares at final price
            cash        -= (-hedge_shares) * S   # hedge_shares is negative (short)
            hedge_shares = 0.0
            hedge_value  = 0.0

            cash_after_hedge_close = cash

            # 2. Settle option
            if close_at_expiry:
                intrinsic = (max(S - K, 0.0) if option_type == "call"
                             else max(K - S, 0.0))
                final_option_value = position * intrinsic * total_units
            else:
                final_option_value = position * OP * total_units
            print(cash, final_option_value)
            cash += final_option_value

            # 3. Final PnL
            option_pnl         = final_option_value - option_cost
            hedge_pnl          = cash_after_hedge_close          # shares+cash, no option
            total_hedged_pnl   = option_pnl + hedge_pnl          # = cash (all-in)
            total_unhedged_pnl = option_pnl

        results.append({
            "hedge_shares"      : hedge_shares,
            "hedge_value"       : hedge_value,
            "cash_account"      : cash,
            "option_pnl"        : option_pnl,
            "hedge_pnl"         : hedge_pnl,
            "total_hedged_pnl"  : total_hedged_pnl,
            "total_unhedged_pnl": total_unhedged_pnl,
        })

    pnl_cols  = ["hedge_shares","hedge_value","cash_account",
                 "option_pnl","hedge_pnl","total_hedged_pnl","total_unhedged_pnl"]
    results_df = pd.DataFrame(results, index=df.index)
    full_df    = df.copy()
    full_df[pnl_cols] = results_df[pnl_cols]

    return results_df, full_df
