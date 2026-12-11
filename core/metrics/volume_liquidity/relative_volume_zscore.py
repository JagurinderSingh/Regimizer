"""Volume z-score. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(V_t - mean(V)) / std(V), V including today."""
    v = ohlc_df["adjVolume"].astype("float64")
    v = v.where((v >= 0) & (v < np.inf))  # zero is a real value
    out = np.full(len(ohlc_df), np.nan)
    if len(ohlc_df) >= window:
        # each row of a view ends at its own date, so nothing later is ever read
        w_x = sliding_window_view(v.to_numpy(), window)
        complete = ~np.isnan(w_x).any(axis=1)
        x = w_x[complete]
        values = np.full(len(complete), np.nan)
        varies = np.ptp(x, axis=1) > 0  # undefined when volume never changes
        y = x[varies]
        z = np.full(len(x), np.nan)
        z[varies] = (y[:, -1] - y.mean(axis=1)) / y.std(axis=1, ddof=1)
        values[complete] = z
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="relative_volume_zscore",
    name="Relative volume z-score",
    group="volume_liquidity",
    description="How unusual today's volume is compared with the window, in standard deviations.",
    compute=compute,
    min_window=2,
    required_columns=("adjVolume",),
    direction="neutral",
    color="#F0ABFC",
    value_format="number",
    aliases=("rvol", "volume spike"),
)
