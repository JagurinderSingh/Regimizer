"""Trend efficiency. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """abs(ln(P_t / P_(t-W))) / sum(abs(daily log returns))."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = np.log(price / price.shift(1)).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        travelled = np.abs(x).sum(axis=1)
        one_way = (x >= 0).all(axis=1) | (x <= 0).all(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.abs(x.sum(axis=1)) / travelled  # log returns add up to ln(P_t / P_(t-W))
        ratio = np.where(one_way, 1.0, ratio)  # exactly 1, so straight paths tie when ranked
        values[complete] = np.where(travelled > 0, ratio, np.nan)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="trend_efficiency",
    name="Trend efficiency",
    group="serial_dependence",
    description="Net move divided by the total distance travelled: 1 is a straight line, 0 is pure noise.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="neutral",
    color="#A5B4FC",
    value_format="ratio",
    aliases=("efficiency ratio", "trendiness"),
)
