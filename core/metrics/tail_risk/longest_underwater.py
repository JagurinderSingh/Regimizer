"""Longest underwater stretch (days). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Longest run of consecutive days with the price below its in-window peak, in days."""
    price = positive(ohlc_df["adjClose"])

    def fn(x: np.ndarray) -> np.ndarray:
        under = x < np.maximum.accumulate(x, axis=1)
        idx = np.arange(x.shape[1])
        last_dry = np.maximum.accumulate(np.where(~under, idx, -1), axis=1)  # index of the latest day at a peak
        return np.where(under, idx - last_dry, 0).max(axis=1).astype("float64")

    # `window` returns span `window + 1` prices, as in the other drawdown metrics.
    return to_series(window_apply(price, window + 1, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="longest_underwater",
    name="Longest underwater stretch",
    group="tail_risk",
    description="The longest run of consecutive days spent below a prior in-window peak, in days.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#BE123C",
    value_format="number",
    aliases=("underwater", "time under water", "longest drawdown", "drawdown length"),
)
