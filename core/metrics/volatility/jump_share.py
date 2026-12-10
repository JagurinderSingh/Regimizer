"""Jump share (%). Coarse: many exact zeros."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """max(0, 1 - BV / RV) * 100; blank when RV is 0."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        pairs = np.full(len(r), np.nan)
        pairs[1:] = np.abs(r[1:]) * np.abs(r[:-1])
        rv = sliding_window_view(r ** 2, window).mean(axis=1)
        bv = np.pi / 2 * sliding_window_view(pairs, window - 1).mean(axis=1)[1:]
        with np.errstate(divide="ignore", invalid="ignore"):
            share = np.where(rv > 0, 1 - bv / rv, np.nan)
        out[window - 1:] = np.maximum(share, 0.0) * 100  # NaN stays NaN
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="jump_share",
    name="Jump share",
    group="volatility",
    description="Share of the window's squared movement that comes from jumps, in percent. Often exactly zero, so it moves in steps.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#C2410C",
    value_format="pct",
    aliases=("jumps", "jump ratio"),
)
