"""Mean daily log return (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import log_returns, positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(ln(P_t / P_(t-1))) over the window, in percent per day."""
    r = log_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: x.mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="mean_log_return",
    name="Mean log return (daily)",
    group="return_distribution",
    description="Average daily continuously compounded return over the window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#0EA5E9",
    value_format="pct",
    aliases=("log return", "continuous return"),
)
