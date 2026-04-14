"""
greeks.py
─────────────────────────────────────────────────────────────
Analytical Black-Scholes Greeks.
All values are per-share (position scaling is handled in hedging.py).
─────────────────────────────────────────────────────────────
"""

import numpy as np
from scipy.stats import norm
from black_scholes import d1, d2


def delta(S: float, K: float, T: float, r: float, sigma: float,
          option_type: str) -> float:
    """
    Delta: sensitivity of option price to a $1 move in S.
    Call delta ∈ (0, 1),  Put delta ∈ (-1, 0).
    """
    if option_type not in ("call", "put"):
        raise ValueError("option_type must be 'call' or 'put'")
    D1 = d1(S, K, T, r, sigma)
    if option_type == "call":
        return 1.0 if T <= 0 and S > K else (0.0 if T <= 0 else norm.cdf(D1))
    else:
        return -1.0 if T <= 0 and S < K else (0.0 if T <= 0 else norm.cdf(D1) - 1.0)


def gamma(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """
    Gamma: rate of change of delta per $1 move in S (same for calls and puts).
    """
    if T <= 0:
        return 0.0
    D1 = d1(S, K, T, r, sigma)
    return norm.pdf(D1) / (S * sigma * np.sqrt(T))


def theta(S: float, K: float, T: float, r: float, sigma: float,
          option_type: str) -> float:
    """
    Theta: daily time decay (divided by 365).
    Typically negative — option loses value as time passes.
    """
    if option_type not in ("call", "put"):
        raise ValueError("option_type must be 'call' or 'put'")
    if T <= 0:
        return 0.0
    D1 = d1(S, K, T, r, sigma)
    D2 = d2(S, K, T, r, sigma)
    common = -(S * norm.pdf(D1) * sigma) / (2 * np.sqrt(T))
    if option_type == "call":
        return (common - r * K * np.exp(-r * T) * norm.cdf(D2)) / 365
    else:
        return (common + r * K * np.exp(-r * T) * norm.cdf(-D2)) / 365


def vega(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """
    Vega: sensitivity of option price to a 1-unit change in sigma (same for calls and puts).
    Divide by 100 for per-1% interpretation.
    """
    if T <= 0:
        return 0.0
    D1 = d1(S, K, T, r, sigma)
    return S * norm.pdf(D1) * np.sqrt(T)


def rho(S: float, K: float, T: float, r: float, sigma: float,
        option_type: str) -> float:
    """
    Rho: sensitivity of option price to a 1-unit change in r.
    Divide by 100 for per-1% interpretation.
    """
    if option_type not in ("call", "put"):
        raise ValueError("option_type must be 'call' or 'put'")
    if T <= 0:
        return 0.0
    D2 = d2(S, K, T, r, sigma)
    if option_type == "call":
        return K * T * np.exp(-r * T) * norm.cdf(D2)
    else:
        return -K * T * np.exp(-r * T) * norm.cdf(-D2)
