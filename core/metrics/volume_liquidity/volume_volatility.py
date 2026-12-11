"""Coefficient of variation of volume. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """std(V) / mean(V)."""
    v = ohlc_df["adjVolume"].astype("float64")
    v = v.where((v >= 0) & (v < np.inf))  # zero is a real value
    out = np.full(len(ohlc_df), np.nan)
    if len(ohlc_df) >= window:
        # each row of a view ends at its own date, so nothing later is ever read
        w_x = sliding_window_view(v.to_numpy(), window)
        complete = ~np.isnan(w_x).any(axis=1)
        x = w_x[complete]
        values = np.full(len(complete), np.nan)
        mean = x.mean(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            values[complete] = np.where(mean > 0, x.std(axis=1, ddof=1) / mean, np.nan)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="volume_volatility",
    name="Volume volatility",
    group="volume_liquidity",
    description="How erratic daily volume was, relative to its average.",
    compute=compute,
    min_window=2,
    required_columns=("adjVolume",),
    direction="neutral",
    color="#C026D3",
    value_format="ratio",
    aliases=("volume variability",),
)
