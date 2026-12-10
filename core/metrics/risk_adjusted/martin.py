"""Martin ratio over the window. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(P_t / P_(t-W) - 1) / ulcer index, both as fractions."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf)).to_numpy()  # bad prices stay blank
    out = np.full(len(price), np.nan)
    if len(price) > window:
        # `window` returns span `window + 1` prices; each row ends at its own date.
        w = sliding_window_view(price, window + 1)
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        growth = x[:, -1] / x[:, 0] - 1
        depth = 1 - x / np.maximum.accumulate(x, axis=1)
        ulcer = np.sqrt((depth ** 2).mean(axis=1))
        with np.errstate(divide="ignore", invalid="ignore"):
            values[complete] = np.where(ulcer > 0, growth / ulcer, np.nan)
        out[window:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="martin_ratio",
    name="Martin ratio",
    group="risk_adjusted",
    description="Window return divided by the ulcer index. Blank when there was no drawdown.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#16A34A",
    value_format="ratio",
    aliases=("martin", "ulcer performance index"),
)
