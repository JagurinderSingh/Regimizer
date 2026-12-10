"""Z-score of the latest daily return. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(r_t - mean(r)) / std(r), where r includes today."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        varies = x.max(axis=1) > x.min(axis=1)  # undefined when all returns are equal
        y = x[varies]
        z = np.full(len(x), np.nan)
        z[varies] = (y[:, -1] - y.mean(axis=1)) / y.std(axis=1, ddof=1)
        values[complete] = z
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="return_zscore",
    name="Return z-score",
    group="return_distribution",
    description="How far the latest daily return sits from the window's average, in standard deviations.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="neutral",
    color="#7DD3FC",
    value_format="number",
    aliases=("z score", "zscore"),
)
