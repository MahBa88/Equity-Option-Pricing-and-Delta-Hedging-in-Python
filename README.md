# Equity Derivatives Analytics
### Black-Scholes Pricing · Greeks · Delta Hedging in Python

---

## Overview

This project implements an end-to-end equity derivatives analytics pipeline. It downloads historical stock price data, estimates rolling volatility, prices European options using Black-Scholes, computes the full set of Greeks, and simulates a daily delta-hedging strategy. The final output includes structured CSV files and six polished charts comparing hedged and unhedged P&L.


---

## Project Structure

```
equity-derivatives-project/
│
├── config.py                  # All parameters — edit here only
│
├── src/
│   ├── black_scholes.py       # BS call/put pricing, d1, d2
│   ├── greeks.py              # Delta, Gamma, Theta, Vega, Rho
│   ├── volatility.py          # Rolling historical volatility
│   ├── data_loader.py         # Download price data, compute log returns
│   ├── hedging.py             # Delta hedge simulation
│   └── plots.py               # All chart generation
│
├── main.py                    # End-to-end runner
├── requirements.txt
│
├── data/
│   └── raw_prices.csv         # Downloaded OHLC data
│
└── outputs/
    ├── option_prices.csv      # Daily option metrics and Greeks
    ├── hedge_pnl.csv          # Daily hedge P&L breakdown
    └── figures/
        ├── 1_stock_price.png
        ├── 2_option_price.png
        ├── 3_volatility.png
        ├── 4_greeks.png
        ├── 5_hedged_pnl.png
        └── 6_unhedged_pnl.png
```

---

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

All parameters are controlled from `config.py`. No other file needs to be edited for a standard run.

---

## Configuration (`config.py`)

| Parameter | Default | Description |
|---|---|---|
| `TICKER` | `"AAPL"` | Underlying stock ticker |
| `START_DATE` | `"2023-01-01"` | Historical data start |
| `END_DATE` | `"2024-01-01"` | Historical data end |
| `OPTION_TYPE` | `"call"` | `"call"` or `"put"` |
| `POSITION` | `1` | `+1` long, `-1` short |
| `RISK_FREE` | `0.04` | Annualised continuously-compounded risk-free rate |
| `MATURITY_DAYS` | `60` | Option life in trading days |
| `VOL_WINDOW` | `21` | Rolling volatility window in trading days |
| `CONTRACT_SIZE` | `100` | Shares per contract (exchange standard) |
| `NUM_CONTRACTS` | `1` | Number of contracts traded |
| `REBALANCE_PERIOD` | `1` | Calendar days between hedge rebalances |
| `CLOSE_AT_EXPIRY` | `True` | `True` → intrinsic value settlement; `False` → BS mark |
| `HEDGE_REBAL` | `"ideal"` | `"ideal"` uses same-day close; `"real"` uses next-day open |

---

## Methodology

### 1. Data
Daily adjusted close and open prices are downloaded via `yfinance`. A synthetic GBM price series is generated as a fallback if the download fails (e.g. no internet access).

### 2. Volatility
Rolling historical volatility is computed over a 21-trading-day window and annualised by multiplying by √252. This is used as the volatility input to Black-Scholes on each day.

### 3. Option Pricing — Black-Scholes
European call and put prices are computed analytically:

```
d1 = [ ln(S/K) + (r + σ²/2)·T ] / (σ·√T)
d2 = d1 − σ·√T

Call = S·N(d1) − K·e^(−rT)·N(d2)
Put  = K·e^(−rT)·N(−d2) − S·N(−d1)
```

The strike K is set to the closing price on the first day of the option window (at-the-money at inception).

### 4. Greeks

| Greek | Measures | Notes |
|---|---|---|
| **Delta (Δ)** | Price sensitivity to $1 move in S | Call ∈ (0,1), Put ∈ (−1,0) |
| **Gamma (Γ)** | Rate of change of delta | Same for calls and puts |
| **Vega (ν)** | Price sensitivity to volatility | Same for calls and puts |
| **Theta (Θ)** | Daily time decay | Per calendar day (÷365) |
| **Rho (ρ)** | Price sensitivity to interest rate | Differs for calls and puts |

All Greeks are computed per share. Position scaling (`POSITION × CONTRACT_SIZE × NUM_CONTRACTS`) is applied in the hedging module.

### 5. Delta Hedging

The simulation holds one option position and continuously adjusts a share position to maintain a delta-neutral portfolio.

**At inception (day 0):**
```
option_cost  = position × option_price × contract_size × num_contracts
hedge_shares = −position × delta × contract_size × num_contracts
cash         = +position × delta × S × contract_size × num_contracts
```

The cash and share legs net to zero on day 0, so `hedge_pnl = 0` at inception by construction.

**Each subsequent day:**
```
cash    *= exp(r × days_elapsed / 365)         # interest accrual
new_shares = −position × delta × total_units
cash    −= (new_shares − old_shares) × S       # rebalancing trade
```

**At expiry:**
1. Short share position is bought back at the final stock price
2. Option settles to intrinsic value (if `CLOSE_AT_EXPIRY=True`) or BS mark
3. Final intrinsic value is added to cash

**P&L decomposition:**
```
option_pnl         = position × (option_mtm − option_cost)
hedge_pnl          = hedge_value + cash          # hedge leg only; = 0 at inception
total_hedged_pnl   = option_pnl + hedge_pnl
total_unhedged_pnl = option_pnl
```

**Rebalancing modes (`HEDGE_REBAL`):**
- `"ideal"` — trades execute at the same-day closing price. Cleaner for backtesting.
- `"real"` — trades execute at the next day's opening price. More realistic; the decision is made at close but filled at the following open.

**Interest accrual** uses the actual number of calendar days between consecutive rows, so weekends and holidays are correctly accounted for.


## Outputs

### `option_prices.csv`
| Column | Description |
|---|---|
| `date` | Trading date |
| `open` | Opening price |
| `close` | Closing price |
| `log_return` | Daily log return |
| `vol21` | 21-day rolling annualised volatility |
| `T` | Time to maturity in years |
| `option_price` | BS option price (per share) |
| `delta` | Δ |
| `gamma` | Γ |
| `vega` | ν |
| `theta` | Θ (per calendar day) |
| `rho` | ρ |

### `hedge_pnl.csv`
| Column | Description |
|---|---|
| `hedge_shares` | Shares held in hedge position |
| `hedge_value` | Market value of hedge shares |
| `cash_account` | Running cash balance (includes interest) |
| `option_pnl` | P&L from option leg vs. inception cost |
| `hedge_pnl` | P&L from hedge leg (shares + cash) |
| `total_hedged_pnl` | `option_pnl + hedge_pnl` |
| `total_unhedged_pnl` | `option_pnl` only |

---

## Charts

| File | Content |
|---|---|
| `1_stock_price.png` | Closing price over the option life |
| `2_option_price.png` | BS option price (per share) over time |
| `3_volatility.png` | Rolling 21-day annualised volatility |
| `4_greeks.png` | 2×2 subplot: Delta, Gamma, Vega, Theta |
| `5_hedged_pnl.png` | Total hedged portfolio P&L over time |
| `6_unhedged_pnl.png` | Unhedged (option only) P&L over time |

---

## Key Intuitions

**Why is unhedged P&L sometimes higher than hedged?**
Delta hedging eliminates directional exposure. If the stock makes a large sustained move in the favourable direction, the hedge continuously offsets those gains. Hedging sacrifices upside in exchange for path-independence — the hedged portfolio profits when realised volatility exceeds implied volatility, regardless of direction.

**What does the hedge cost?**
In a perfect Black-Scholes world (continuous rebalancing, constant vol), the cost of the hedge equals the premium received exactly, and the writer breaks even. In practice, discrete rebalancing and changing volatility create slippage — this slippage is what `total_hedged_pnl` measures for the writer.

**Gamma vs. Theta**
Buying an option means buying gamma (you profit from large moves) and paying theta (you lose value each day). In a choppy, range-bound market, theta wins. In a volatile, mean-reverting market, gamma wins.
