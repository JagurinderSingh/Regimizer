"""Sample skewness of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Adjusted Fisher-Pearson sample skewness (the pandas `.skew()` formula)."""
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
        m3 = (d ** 3).mean(axis=1)
        n = window
        s = np.full(len(x), np.nan)
        s[varies] = np.sqrt(n * (n - 1)) / (n - 2) * m3 / m2 ** 1.5
        values[complete] = s
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="skewness",
    name="Skewness",
    group="return_distribution",
    description="Lopsidedness of daily returns: positive means the larger surprises were upward.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose",),
    direction="good",
    color="#0284C7",
    value_format="number",
    aliases=("skew", "asymmetry"),
)
