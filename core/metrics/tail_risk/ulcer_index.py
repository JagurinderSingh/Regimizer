"""Ulcer index (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt(mean(depth^2)) over the window's prices, in percent."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf)).to_numpy()  # bad prices stay blank
    out = np.full(len(price), np.nan)
    if len(price) > window:
        # `window` returns span `window + 1` prices; each row ends at its own date.
        paths = sliding_window_view(price, window + 1)
        complete = ~np.isnan(paths).any(axis=1)
        x = paths[complete]
        values = np.full(len(paths), np.nan)
        depth = 1 - x / np.maximum.accumulate(x, axis=1)  # distance below the in-window peak so far
        values[complete] = np.sqrt((depth ** 2).mean(axis=1)) * 100
        out[window:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="ulcer_index",
    name="Ulcer index",
    group="tail_risk",
    description="Root-mean-square drawdown over the window, which weighs deep falls more, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#F43F5E",
    value_format="pct",
    aliases=("ulcer",),
)
