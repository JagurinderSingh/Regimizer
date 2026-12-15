"""Distance below the window's highest close (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(close / highest close of the window - 1) * 100; 0 means a new high, negative means below it."""
    price = positive(ohlc_df["adjClose"])
    return to_series(window_apply(price, window, lambda x: (x[:, -1] / x.max(axis=1) - 1.0) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="dist_from_high",
    name="Distance from window high",
    group="trend_momentum",
    description="How far today's close is below the highest close of the window, in percent. A window of 252 gives the classic 52-week high distance.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#5EEAD4",
    value_format="pct",
    anchor=0.0,
    aliases=("52 week high", "off high", "new highs", "drawdown from high", "proximity to high"),
)
