"""
data_loader.py
─────────────────────────────────────────────────────────────
Download, clean, and prepare historical price data.
Falls back to synthetic GBM data if yfinance is unavailable.
─────────────────────────────────────────────────────────────
"""

import warnings
import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")


def download_price_data(ticker: str, start_d: str, end_d: str) -> pd.DataFrame:
    """
    Download daily adjusted open and close prices from Yahoo Finance.
    Falls back to synthetic GBM data if the download fails.

    Returns a DataFrame with a double column 'open' and 'close' indexed by date.
    """
    try:
        data = yf.download(ticker, start=start_d, end=end_d,
                           auto_adjust=True, progress=False)
        if data.empty:
            raise ValueError("Empty response from yfinance.")
        data.columns = [col[0].lower() if isinstance(col, tuple) else col.lower()
                        for col in data.columns]
        df = data[["open", "close"]].copy()
        df["open"] = df["open"].round(3)
        df["close"] = df["close"].round(3)
        df.index.name = "date"
        df.dropna(inplace=True)
        print(f"Data for {ticker} from {start_d} to {end_d} downloaded. "
              f"{len(df)} data points.")
        return df
    except Exception as e:
        print(f"yfinance download failed ({e}). Using synthetic GBM data.")
        return _synthetic_prices(ticker, start_d, end_d)


def _synthetic_prices(ticker: str, start_d: str, end_d: str,
                      S0: float = 185.0, mu: float = 0.10,
                      sigma: float = 0.20, seed: int = 42) -> pd.DataFrame:
    """Simulate daily prices via Geometric Brownian Motion."""
    rng   = np.random.default_rng(seed)
    dates = pd.bdate_range(start=start_d, end=end_d)
    n     = len(dates)
    dt    = 1 / 252
    rets  = np.exp((mu - 0.5 * sigma**2) * dt
                   + sigma * np.sqrt(dt) * rng.standard_normal(n))
    df = pd.DataFrame({"open": S0 * np.cumprod(rets), "close": S0 * np.cumprod(rets)}, index=dates)
    df.index.name = "date"
    print(f"Synthetic GBM data generated for {ticker}: {n} data points.")
    return df


def compute_log_returns(df: pd.DataFrame) -> pd.DataFrame:
    """Add a 'log_return' column. First row (NaN) is dropped."""
    df = df.copy()
    df["log_return"] = np.log(df["close"] / df["close"].shift(1))
    df.dropna(inplace=True)
    print("Daily log returns calculated.")
    return df


def save_data(df: pd.DataFrame, path: str) -> None:
    """Save DataFrame to CSV."""
    df.to_csv(path)
    print(f"Data saved to {path}.")
