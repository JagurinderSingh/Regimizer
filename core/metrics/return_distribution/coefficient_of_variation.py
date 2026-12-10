"""Coefficient of variation of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """std(r) / abs(mean(r)); blank if the mean is 0."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        mean = x.mean(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            values[complete] = np.where(mean != 0, x.std(axis=1, ddof=1) / np.abs(mean), np.nan)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="coefficient_of_variation",
    name="Coefficient of variation",
    group="return_distribution",
    description="Variability of daily returns per unit of average return, ignoring its sign.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#06B6D4",
    value_format="ratio",
    aliases=("cv", "variation"),
)
