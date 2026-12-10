"""Hit rate (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Share of returns above zero, in percent."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        values[complete] = (x > 0).sum(axis=1) / window * 100
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="hit_rate",
    name="Hit rate",
    group="return_distribution",
    description="Share of days in the window that closed up, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#60A5FA",
    value_format="pct",
    aliases=("win rate", "up days"),
)
