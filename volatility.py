"""
volatility.py
─────────────────────────────────────────────────────────────
Rolling historical volatility from log returns.
─────────────────────────────────────────────────────────────
"""

import numpy as np
import pandas as pd
import warnings

warnings.filterwarnings("ignore")


def rolling_volatility(df: pd.DataFrame, window: int = 21,
                       trading_days: int = 252) -> pd.DataFrame:
    """
    Compute annualised rolling historical volatility and add it as a new column.

    Parameters
    ----------
    df           : DataFrame containing a 'log_return' column
    window       : Rolling window in trading days (default 21 ≈ 1 month)
    trading_days : Trading days per year for annualisation (default 252)

    Returns
    -------
    Copy of df with column f'vol{window}' added.
    """
    df_out = df.copy()
    df_out[f"vol{window}"] = (
        df_out["log_return"]
        .rolling(window)
        .std(ddof=1)
        .mul(np.sqrt(trading_days))
    )
    print(f"Rolling volatility for window of size {window} is added.")
    return df_out
