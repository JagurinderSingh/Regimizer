"""Median absolute deviation (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """median(abs(r - median(r))), in percent."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        median = np.median(x, axis=1, keepdims=True)
        values[complete] = np.median(np.abs(x - median), axis=1) * 100
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="median_abs_deviation",
    name="Median absolute deviation",
    group="return_distribution",
    description="The typical distance of daily returns from their median, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#22D3EE",
    value_format="pct",
    aliases=("mad",),
)
