"""Bipower volatility (annualized, %), jump-robust."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt(pi/2 * mean(|r_i| * |r_(i-1)|)) over the adjacent pairs in the window."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        # `window` returns hold `window - 1` adjacent pairs, all inside the window.
        pairs = np.full(len(r), np.nan)
        pairs[1:] = np.abs(r[1:]) * np.abs(r[:-1])
        mean = sliding_window_view(pairs, window - 1).mean(axis=1)
        out[window - 1:] = np.sqrt(np.pi / 2 * mean[1:]) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="bipower_variation",
    name="Bipower volatility",
    group="volatility",
    description="Annualized volatility from products of neighbouring daily moves, which dampens one-off jumps, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#FB923C",
    value_format="pct",
    aliases=("bipower", "jump robust volatility"),
)
