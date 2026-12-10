"""Sample excess kurtosis of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Bias-corrected sample excess kurtosis (the pandas `.kurt()` formula)."""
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
        d = x[varies] - x[varies].mean(axis=1, keepdims=True)
        m2 = (d ** 2).mean(axis=1)
        m4 = (d ** 4).mean(axis=1)
        n = window
        k = np.full(len(x), np.nan)
        k[varies] = (n - 1) / ((n - 2) * (n - 3)) * ((n + 1) * (m4 / m2 ** 2 - 3) + 6)
        values[complete] = k
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="excess_kurtosis",
    name="Excess kurtosis",
    group="return_distribution",
    description="How heavy the extremes of daily returns were compared with a bell curve.",
    compute=compute,
    min_window=4,
    required_columns=("adjClose",),
    direction="risk",
    color="#0369A1",
    value_format="number",
    aliases=("kurtosis", "fat tails"),
)
