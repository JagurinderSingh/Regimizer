"""Annualized Sortino ratio with a zero target. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(r) / sqrt(mean(min(r, 0)^2)) * sqrt(252)."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        downside = np.sqrt((np.minimum(x, 0.0) ** 2).mean(axis=1))
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = x.mean(axis=1) / downside * np.sqrt(TRADING_DAYS_PER_YEAR)
        values[complete] = np.where(downside > 0, ratio, np.nan)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="sortino",
    name="Sortino (no risk-free)",
    group="risk_adjusted",
    description="Average daily return per unit of downside movement, annualized. Blank when there were no losing days.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#10B981",
    value_format="ratio",
    aliases=("sortino ratio",),
)
