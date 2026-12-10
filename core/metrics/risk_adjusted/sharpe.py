"""Annualized Sharpe ratio without a risk-free rate. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(r) / std(r) * sqrt(252)."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        varies = x.max(axis=1) > x.min(axis=1)  # undefined when all returns are equal
        y = x[varies]
        ratio = np.full(len(x), np.nan)
        ratio[varies] = y.mean(axis=1) / y.std(axis=1, ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)
        values[complete] = ratio
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="sharpe",
    name="Sharpe (no risk-free)",
    group="risk_adjusted",
    description="Average daily return per unit of its variability, annualized. No risk-free rate is subtracted.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#22C55E",
    value_format="ratio",
    aliases=("sharpe ratio",),
)
