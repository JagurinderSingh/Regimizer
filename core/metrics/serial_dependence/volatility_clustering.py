"""Volatility clustering. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Lag-1 autocorrelation of squared returns."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        y = x ** 2
        # the `window - 1` neighbouring pairs inside the window
        now, before = y[:, 1:], y[:, :-1]
        varies = (np.ptp(now, axis=1) > 0) & (np.ptp(before, axis=1) > 0)  # else undefined
        a = now[varies] - now[varies].mean(axis=1, keepdims=True)
        b = before[varies] - before[varies].mean(axis=1, keepdims=True)
        result = np.full(len(x), np.nan)
        result[varies] = (a * b).sum(axis=1) / np.sqrt((a ** 2).sum(axis=1) * (b ** 2).sum(axis=1))
        values[complete] = np.clip(result, -1.0, 1.0)  # remove rounding overshoot
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="volatility_clustering",
    name="Volatility clustering",
    group="serial_dependence",
    description="Whether big moves tend to be followed by big moves, in either direction.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose",),
    direction="risk",
    color="#818CF8",
    value_format="ratio",
    aliases=("arch effect", "clustering"),
)
