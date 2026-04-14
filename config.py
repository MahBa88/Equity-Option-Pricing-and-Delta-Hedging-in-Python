"""
config.py
─────────────────────────────────────────────────────────────
Central configuration for the equity derivatives project.
Edit this file to change any simulation parameter.
─────────────────────────────────────────────────────────────
"""

# ── Underlying ────────────────────────────────────────────────────────────────
TICKER      = "AAPL"
START_DATE  = "2023-01-01"
END_DATE    = "2024-01-01"

# ── Option ────────────────────────────────────────────────────────────────────
OPTION_TYPE   = "call"   # "call" or "put"
POSITION      = 1        # +1 = long, -1 = short
RISK_FREE     = 0.04     # annualised continuously-compounded risk-free rate
MATURITY_DAYS = 60       # option life in trading days
VOL_WINDOW    = 21       # rolling historical volatility window (trading days)

# ── Contract ──────────────────────────────────────────────────────────────────
CONTRACT_SIZE  = 100     # shares per options contract (exchange standard)
NUM_CONTRACTS  = 1       # number of contracts traded

# ── Hedging ───────────────────────────────────────────────────────────────────
REBALANCE_PERIOD = 1     # rebalancing frequency in calendar days (1 = daily)
CLOSE_AT_EXPIRY  = True  # True  → settle to intrinsic value at expiry
                         # False → settle to BS mark-to-market at expiry
HEDGE_REBAL     = "ideal"  # "ideal" (rebalance using close price on the same day) or "real" (rebalance using open price of the next day)

# ── Paths ─────────────────────────────────────────────────────────────────────
DATA_PATH = "data/raw_prices.csv"
OUT_DIR   = "outputs"
FIG_DIR   = "outputs/figures"
