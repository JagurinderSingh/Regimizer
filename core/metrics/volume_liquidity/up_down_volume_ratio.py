"""Up/down volume ratio. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sum(V on up days) / sum(V on down days)."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    v = ohlc_df["adjVolume"].astype("float64")
    v = v.where((v >= 0) & (v < np.inf))  # zero is a real value
    r = price / price.shift(1) - 1
    out = np.full(len(ohlc_df), np.nan)
    if len(ohlc_df) >= window:
        # each row of a view ends at its own date, so nothing later is ever read
        w_x = sliding_window_view(v.to_numpy(), window)
        w_y = sliding_window_view(r.to_numpy(), window)
        complete = ~np.isnan(w_x).any(axis=1) & ~np.isnan(w_y).any(axis=1)
        x = w_x[complete]
        y = w_y[complete]
        values = np.full(len(complete), np.nan)
        up = np.where(y > 0, x, 0.0).sum(axis=1)
        down = np.where(y < 0, x, 0.0).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            values[complete] = np.where(down > 0, up / down, np.nan)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="up_down_volume_ratio",
    name="Up/down volume ratio",
    group="volume_liquidity",
    description="Volume on up days divided by volume on down days.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose", "adjVolume"),
    direction="neutral",
    color="#BE185D",
    value_format="ratio",
    aliases=("up down volume", "accumulation"),
)
