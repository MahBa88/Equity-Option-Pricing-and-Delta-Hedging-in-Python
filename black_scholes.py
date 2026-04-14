"""
black_scholes.py
─────────────────────────────────────────────────────────────
Black-Scholes pricing formulas for European call and put options.

All functions follow the standard Black-Scholes (1973) notation:
  S     : current stock price
  K     : strike price
  T     : time to maturity in years
  r     : continuously-compounded risk-free rate (annualised)
  sigma : annualised volatility
─────────────────────────────────────────────────────────────
"""

import numpy as np
from scipy.stats import norm


def d1(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """First Black-Scholes auxiliary variable."""
    return (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))


def d2(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """
    Second Black-Scholes auxiliary variable.
    Defined as d1 - sigma*sqrt(T), which is algebraically identical to the
    direct formula (np.log(S/K) + (r - 0.5*sigma**2)*T) / (sigma*sqrt(T)).
    """
    return d1(S, K, T, r, sigma) - sigma * np.sqrt(T)


def bs_call_pricer(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """Price a European call option using Black-Scholes."""
    if T <= 0:
        return max(S - K, 0.0)
    D1, D2 = d1(S, K, T, r, sigma), d2(S, K, T, r, sigma)
    return S * norm.cdf(D1) - K * np.exp(-r * T) * norm.cdf(D2)


def bs_put_pricer(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """Price a European put option using Black-Scholes."""
    if T <= 0:
        return max(K - S, 0.0)
    D1, D2 = d1(S, K, T, r, sigma), d2(S, K, T, r, sigma)
    return K * np.exp(-r * T) * norm.cdf(-D2) - S * norm.cdf(-D1)
