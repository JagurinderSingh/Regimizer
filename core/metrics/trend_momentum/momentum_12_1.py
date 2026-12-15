"""12-1 month momentum (fixed 252 / 21 days). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, shifted, to_series

LONG, SKIP = 252, 21


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(close 21 days ago / close 252 days ago - 1) * 100: the past year's return, skipping the latest month. Ignores `window`."""
    price = positive(ohlc_df["adjClose"])
    return to_series((safe_divide(shifted(price, SKIP), shifted(price, LONG)) - 1.0) * 100.0, ohlc_df.index)


SPEC = MetricSpec(
    id="momentum_12_1",
    name="Momentum 12-1 months",
    group="trend_momentum",
    description="The classic momentum factor: the return from 12 months ago to 1 month ago, in percent. Fixed 252/21 trading days.",
    compute=compute,
    min_window=LONG,
    required_columns=("adjClose",),
    direction="good",
    color="#2DD4BF",
    value_format="pct",
    anchor=0.0,
    aliases=("momentum", "12 1 momentum", "jegadeesh titman", "price momentum", "relative strength"),
    window_independent=True,
    fixed_label="fixed 252/21 days",
    raw_column="momentum_12_1_pct",
    percentile_column="momentum_12_1_percentile",
)
