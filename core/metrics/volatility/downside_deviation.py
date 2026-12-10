"""Downside deviation (annualized, %). Zero is the target."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt(mean(min(r, 0)^2)) over the last `window` returns."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        squares = np.minimum(r, 0.0) ** 2
        mean = sliding_window_view(squares, window).mean(axis=1)
        out[window - 1:] = np.sqrt(mean) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="downside_deviation",
    name="Downside deviation",
    group="volatility",
    description="Annualized root-mean-square of the negative daily returns over the window (up days count as zero), in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#EA580C",
    value_format="pct",
    aliases=("downside volatility", "semi deviation"),
)
