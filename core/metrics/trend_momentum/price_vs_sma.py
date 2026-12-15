"""Price distance from its simple moving average (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(adjusted close / simple average of the last `window` closes - 1) * 100."""
    price = positive(ohlc_df["adjClose"])
    return to_series(window_apply(price, window, lambda x: (x[:, -1] / x.mean(axis=1) - 1.0) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="price_vs_sma",
    name="Price vs moving average (SMA)",
    group="trend_momentum",
    description="How far today's price sits above (positive) or below (negative) its simple moving average over the window, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="neutral",
    color="#14B8A6",
    value_format="pct",
    aliases=("sma", "moving average", "distance from average", "ma distance", "extension"),
)
