"""Interquartile range of daily returns (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Q3(r) - Q1(r), in percent."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        if len(x):
            q1, q3 = np.percentile(x, [25, 75], axis=1)  # quartiles, linear interpolation
            values[complete] = (q3 - q1) * 100
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="interquartile_range",
    name="Interquartile range",
    group="return_distribution",
    description="Width of the middle half of daily returns, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#67E8F9",
    value_format="pct",
    aliases=("iqr",),
)
