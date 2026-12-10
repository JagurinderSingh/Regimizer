"""Gain-to-pain ratio. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sum(r) / abs(sum of negative r)."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        pain = -np.minimum(x, 0.0).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            values[complete] = np.where(pain > 0, x.sum(axis=1) / pain, np.nan)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="gain_to_pain",
    name="Gain-to-pain",
    group="risk_adjusted",
    description="Sum of daily returns divided by the total of the losing days. Blank when there were no losses.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#A3E635",
    value_format="ratio",
    aliases=("gain to pain ratio",),
)
