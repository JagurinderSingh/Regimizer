"""Correlation of volume with absolute return. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """corr(V_i, abs(r_i))."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    v = ohlc_df["adjVolume"].astype("float64")
    v = v.where((v >= 0) & (v < np.inf))  # zero is a real value
    r = price / price.shift(1) - 1
    out = np.full(len(ohlc_df), np.nan)
    if len(ohlc_df) >= window:
        # each row of a view ends at its own date, so nothing later is ever read
        w_x = sliding_window_view(v.to_numpy(), window)
        w_y = sliding_window_view(r.abs().to_numpy(), window)
        complete = ~np.isnan(w_x).any(axis=1) & ~np.isnan(w_y).any(axis=1)
        x = w_x[complete]
        y = w_y[complete]
        values = np.full(len(complete), np.nan)
        varies = (np.ptp(x, axis=1) > 0) & (np.ptp(y, axis=1) > 0)  # else undefined
        a = x[varies] - x[varies].mean(axis=1, keepdims=True)
        b = y[varies] - y[varies].mean(axis=1, keepdims=True)
        result = np.full(len(x), np.nan)
        result[varies] = (a * b).sum(axis=1) / np.sqrt((a ** 2).sum(axis=1) * (b ** 2).sum(axis=1))
        values[complete] = np.clip(result, -1.0, 1.0)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="volume_return_correlation",
    name="Volume-move correlation",
    group="volume_liquidity",
    description="Whether heavier volume went with bigger price moves in either direction.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "adjVolume"),
    direction="neutral",
    color="#DB2777",
    value_format="ratio",
    aliases=("volume correlation",),
)
