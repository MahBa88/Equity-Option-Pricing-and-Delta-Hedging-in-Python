"""
plots.py
─────────────────────────────────────────────────────────────
Polished dark-theme charts for the equity derivatives project.

Exported functions
──────────────────
  plot_stock_price(df, save_path)
  plot_option_price(df, save_path)
  plot_volatility(df, vol_col, save_path)
  plot_greeks(df, save_path)
  plot_hedged_pnl(df, save_path)
  plot_unhedged_pnl(df, save_path)
─────────────────────────────────────────────────────────────
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

# ── Palette ───────────────────────────────────────────────────────────────────
BG_DARK  = "#0f1117"
BG_PANEL = "#1a1d27"
BORDER   = "#2e3147"
TICK_COL = "#7b7f9e"
TEXT_COL = "#c8cce0"
GRID_COL = "#252840"

BLUE    = "#4f9cf9"
ORANGE  = "#f97316"
CYAN    = "#22d3ee"
PURPLE  = "#a78bfa"
GREEN   = "#4ade80"
RED     = "#f87171"
YELLOW  = "#fbbf24"


def _base_fig(nrows: int = 1, ncols: int = 1,
              figsize: tuple = (12, 5)) -> tuple:
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize)
    fig.patch.set_facecolor(BG_DARK)
    ax_list = [axes] if nrows * ncols == 1 else list(axes.flat)
    for ax in ax_list:
        ax.set_facecolor(BG_PANEL)
        ax.tick_params(colors=TICK_COL, labelsize=9)
        ax.xaxis.label.set_color(TEXT_COL)
        ax.yaxis.label.set_color(TEXT_COL)
        for spine in ax.spines.values():
            spine.set_color(BORDER)
        ax.grid(True, color=GRID_COL, linestyle="--", alpha=0.7, linewidth=0.6)
        try:
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
            ax.xaxis.set_major_locator(mdates.MonthLocator())
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right",
                     color=TICK_COL)
        except Exception:
            pass
    return fig, ax_list if nrows * ncols > 1 else ax_list[0]


def _title(ax, text: str) -> None:
    ax.set_title(text, color=TEXT_COL, fontsize=13, fontweight="bold",
                 pad=10, loc="left")


def _save(fig, path: str) -> None:
    if path:
        fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=BG_DARK)
        print(f"Saved: {path}")
    plt.close(fig)


# ── 1. Stock price ────────────────────────────────────────────────────────────
def plot_stock_price(df: pd.DataFrame, save_path: str = None) -> None:
    fig, ax = _base_fig(figsize=(12, 4))
    ax.plot(df.index, df["close"], color=BLUE, linewidth=1.8, label="Close Price")
    ax.fill_between(df.index, df["close"], df["close"].min(),
                    color=BLUE, alpha=0.12)
    _title(ax, "Stock Price Over Time")
    ax.set_ylabel("Price (USD)", color=TEXT_COL)
    ax.legend(facecolor=BG_PANEL, edgecolor=BORDER, labelcolor=TEXT_COL)
    fig.tight_layout()
    _save(fig, save_path)


# ── 2. Option price ───────────────────────────────────────────────────────────
def plot_option_price(df: pd.DataFrame, save_path: str = None) -> None:
    fig, ax = _base_fig(figsize=(12, 4))
    ax.plot(df.index, df["option_price"], color=ORANGE, linewidth=1.8,
            label="Option Price (per share)")
    ax.fill_between(df.index, df["option_price"], 0,
                    color=ORANGE, alpha=0.12)
    _title(ax, "Option Price Over Time")
    ax.set_ylabel("Price (USD)", color=TEXT_COL)
    ax.legend(facecolor=BG_PANEL, edgecolor=BORDER, labelcolor=TEXT_COL)
    fig.tight_layout()
    _save(fig, save_path)


# ── 3. Rolling volatility ─────────────────────────────────────────────────────
def plot_volatility(df: pd.DataFrame, vol_col: str = "vol21",
                    save_path: str = None) -> None:
    vol_pct = df[vol_col].dropna() * 100
    fig, ax = _base_fig(figsize=(12, 4))
    ax.plot(vol_pct.index, vol_pct, color=CYAN, linewidth=1.8,
            label="Rolling Annualised Vol")
    ax.fill_between(vol_pct.index, vol_pct, color=CYAN, alpha=0.12)
    window = vol_col.replace("vol", "")
    _title(ax, f"Rolling Annualised Volatility ({window}-Day Window)")
    ax.set_ylabel("Volatility (%)", color=TEXT_COL)
    ax.legend(facecolor=BG_PANEL, edgecolor=BORDER, labelcolor=TEXT_COL)
    fig.tight_layout()
    _save(fig, save_path)


# ── 4. Greeks (4 subplots) ────────────────────────────────────────────────────
def plot_greeks(df: pd.DataFrame, save_path: str = None) -> None:
    fig, axes = _base_fig(nrows=2, ncols=2, figsize=(14, 8))

    specs = [
        ("delta", "Delta",  BLUE,   "Delta (Δ)"),
        ("gamma", "Gamma",  CYAN,   "Gamma (Γ)"),
        ("vega",  "Vega",   PURPLE, "Vega (ν)"),
        ("theta", "Theta",  RED,    "Theta (Θ) $/day"),
    ]

    for ax, (col, label, color, ylabel) in zip(axes, specs):
        if col not in df.columns:
            ax.text(0.5, 0.5, f"{col} not available",
                    ha="center", va="center", color=TEXT_COL,
                    transform=ax.transAxes)
            continue
        series = df[col].dropna()
        ax.plot(series.index, series, color=color, linewidth=1.6)
        ax.fill_between(series.index, series, alpha=0.1, color=color)
        ax.axhline(0, color=BORDER, linewidth=0.7, linestyle=":")
        _title(ax, label)
        ax.set_ylabel(ylabel, color=TEXT_COL)

    fig.suptitle("Option Greeks Over Time", color=TEXT_COL,
                 fontsize=14, fontweight="bold", y=1.01)
    fig.tight_layout()
    _save(fig, save_path)


# ── 5. Hedged PnL ─────────────────────────────────────────────────────────────
def plot_hedged_pnl(df: pd.DataFrame, save_path: str = None) -> None:
    series = df["total_hedged_pnl"].dropna()
    fig, ax = _base_fig(figsize=(12, 5))
    ax.plot(series.index, series, color=GREEN, linewidth=2.0,
            label="Total Hedged PnL")
    ax.fill_between(series.index, series, 0,
                    where=(series >= 0), color=GREEN, alpha=0.12)
    ax.fill_between(series.index, series, 0,
                    where=(series < 0),  color=RED,   alpha=0.12)
    ax.axhline(0, color=TEXT_COL, linewidth=0.7, linestyle=":")
    _title(ax, "Hedged PnL (Delta-Hedged Portfolio)")
    ax.set_ylabel("PnL (USD)", color=TEXT_COL)
    ax.legend(facecolor=BG_PANEL, edgecolor=BORDER, labelcolor=TEXT_COL)
    fig.tight_layout()
    _save(fig, save_path)


# ── 6. Unhedged PnL ───────────────────────────────────────────────────────────
def plot_unhedged_pnl(df: pd.DataFrame, save_path: str = None) -> None:
    series = df["total_unhedged_pnl"].dropna()
    fig, ax = _base_fig(figsize=(12, 5))
    ax.plot(series.index, series, color=ORANGE, linewidth=2.0,
            linestyle="--", label="Total Unhedged PnL")
    ax.fill_between(series.index, series, 0,
                    where=(series >= 0), color=GREEN, alpha=0.10)
    ax.fill_between(series.index, series, 0,
                    where=(series < 0),  color=RED,   alpha=0.10)
    ax.axhline(0, color=TEXT_COL, linewidth=0.7, linestyle=":")
    _title(ax, "Unhedged PnL (Long Option Only)")
    ax.set_ylabel("PnL (USD)", color=TEXT_COL)
    ax.legend(facecolor=BG_PANEL, edgecolor=BORDER, labelcolor=TEXT_COL)
    fig.tight_layout()
    _save(fig, save_path)
