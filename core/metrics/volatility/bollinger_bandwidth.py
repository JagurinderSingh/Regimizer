"""Bollinger bandwidth (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(upper - lower) / middle * 100 for bands at the window's mean +/- 2 population standard deviations."""
    price = positive(ohlc_df["adjClose"])
    return to_series(
        window_apply(price, window, lambda x: 4.0 * x.std(axis=1, ddof=0) / x.mean(axis=1) * 100.0), ohlc_df.index
    )


SPEC = MetricSpec(
    id="bollinger_bandwidth",
    name="Bollinger bandwidth",
    group="volatility",
    description="Width of the Bollinger bands (mean ± 2 standard deviations of price over the window) as a percentage of their middle.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#FACC15",
    value_format="pct",
    aliases=("bollinger", "band width", "bbw"),
)
