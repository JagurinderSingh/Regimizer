"""Roll spread (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """2 * sqrt(-cov(r_i, r_(i-1))) in percent; blank when cov >= 0."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = price / price.shift(1) - 1
    out = np.full(len(ohlc_df), np.nan)
    if len(ohlc_df) >= window:
        # each row of a view ends at its own date, so nothing later is ever read
        w_x = sliding_window_view(r.to_numpy(), window)
        complete = ~np.isnan(w_x).any(axis=1)
        x = w_x[complete]
        values = np.full(len(complete), np.nan)
        # sample covariance of the `window - 1` neighbouring pairs inside the window
        now, before = x[:, 1:], x[:, :-1]
        products = (now - now.mean(axis=1, keepdims=True)) * (before - before.mean(axis=1, keepdims=True))
        cov = products.sum(axis=1) / (window - 2)
        values[complete] = 200 * np.sqrt(np.where(cov < 0, -cov, np.nan))
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="roll_spread",
    name="Roll spread",
    group="volume_liquidity",
    description="Bid-ask spread implied by day-to-day price bounce, in percent. Blank when returns do not bounce.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose",),
    direction="risk",
    color="#EC4899",
    value_format="pct",
    aliases=("roll", "implied spread"),
)
