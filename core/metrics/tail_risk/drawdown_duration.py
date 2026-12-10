"""Drawdown duration (rows). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Rows since the latest in-window peak."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf)).to_numpy()  # bad prices stay blank
    out = np.full(len(price), np.nan)
    if len(price) > window:
        # `window` returns span `window + 1` prices; each row ends at its own date.
        paths = sliding_window_view(price, window + 1)
        complete = ~np.isnan(paths).any(axis=1)
        x = paths[complete]
        values = np.full(len(paths), np.nan)
        # argmax on the reversed row finds the most recent peak when a high is repeated
        values[complete] = np.argmax(x[:, ::-1], axis=1)
        out[window:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="drawdown_duration",
    name="Drawdown duration",
    group="tail_risk",
    description="Trading days since the latest peak inside the window (0 at a new high). Moves in steps.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#F87171",
    value_format="number",
    aliases=("days since high", "time under water"),
)
