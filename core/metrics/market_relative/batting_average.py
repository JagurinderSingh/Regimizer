"""Batting average versus the benchmark (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Percentage of days the stock's return beat the benchmark's."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    fn = lambda x, y: (x > y).mean(axis=1) * 100.0
    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="batting_average",
    name="Batting average",
    group="market_relative",
    description="Percentage of days the stock did better than the benchmark. 50% means it won as often as it lost.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose", "bm_adjClose"),
    direction="good",
    color="#38BDF8",
    value_format="pct",
    anchor=50.0,
    needs_benchmark=True,
    aliases=("win rate vs benchmark", "hit rate vs benchmark", "outperformance days", "batting"),
)
