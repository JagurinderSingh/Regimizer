"""Mean daily return (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Arithmetic mean of daily adjClose returns over the window, in percent per day."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: x.mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="mean_return",
    name="Mean return (daily)",
    group="return_distribution",
    description="Average daily return over the window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#7DD3FC",
    value_format="pct",
    aliases=("average return", "mean daily return", "arithmetic mean"),
)
