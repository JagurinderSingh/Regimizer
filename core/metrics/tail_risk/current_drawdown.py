"""Current drawdown (positive depth, %). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Today's depth below the in-window peak, in percent."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf)).to_numpy()  # bad prices stay blank
    out = np.full(len(price), np.nan)
    if len(price) > window:
        # `window` returns span `window + 1` prices; each row ends at its own date.
        paths = sliding_window_view(price, window + 1)
        complete = ~np.isnan(paths).any(axis=1)
        x = paths[complete]
        values = np.full(len(paths), np.nan)
        values[complete] = (1 - x[:, -1] / x.max(axis=1)) * 100
        out[window:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="current_drawdown",
    name="Current drawdown",
    group="tail_risk",
    description="How far today's price sits below the window's highest price, as a positive percentage.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#EF4444",
    value_format="pct",
    aliases=("off high",),
)
