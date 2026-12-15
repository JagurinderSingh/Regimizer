"""Slope of the simple moving average (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(SMA today / SMA `window` days ago - 1) * 100, with SMA over `window` closes."""
    sma = window_apply(positive(ohlc_df["adjClose"]), window, lambda x: x.mean(axis=1))
    return to_series((safe_divide(sma, shifted(sma, window)) - 1.0) * 100.0, ohlc_df.index)


SPEC = MetricSpec(
    id="sma_slope",
    name="Moving-average slope",
    group="trend_momentum",
    description="How much the window's simple moving average has risen (positive) or fallen (negative) over the last window of days, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#5EEAD4",
    value_format="pct",
    aliases=("ma slope", "trend slope", "average slope", "sma direction"),
    lookback_windows=2,
)
