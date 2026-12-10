"""Gain/loss ratio of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean of positive returns / abs(mean of negative returns)."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        gains = (x > 0).sum(axis=1)
        losses = (x < 0).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            average_gain = np.where(x > 0, x, 0.0).sum(axis=1) / gains
            average_loss = np.where(x < 0, -x, 0.0).sum(axis=1) / losses
            values[complete] = average_gain / average_loss  # blank without both kinds of day
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="gain_loss_ratio",
    name="Gain/loss ratio",
    group="return_distribution",
    description="Average up day divided by the size of the average down day.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#3B82F6",
    value_format="ratio",
    aliases=("win loss ratio",),
)
