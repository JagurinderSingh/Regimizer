"""Vol-of-vol (scale-free ratio). Needs about two windows of history."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """std / mean of the last `window` readings of rolling `window`-return volatility."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        vol = np.full(len(r), np.nan)
        vol[window - 1:] = sliding_window_view(r, window).std(axis=1, ddof=1)
        readings = sliding_window_view(vol, window)
        mean = readings.mean(axis=1)
        std = readings.std(axis=1, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            out[window - 1:] = np.where(mean > 0, std / mean, np.nan)
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="vol_of_vol",
    name="Vol-of-vol",
    group="volatility",
    description="How much the rolling volatility itself varied over the window, relative to its average level.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#D97706",
    value_format="ratio",
    aliases=("volatility of volatility", "vvol"),
    lookback_windows=2,  # a window of volatility readings, each over a window of returns
)
