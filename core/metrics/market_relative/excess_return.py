"""Excess return over the benchmark (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(stock window return - benchmark window return) * 100, in percentage points."""
    ps, pb = positive(ohlc_df["adjClose"]), positive(ohlc_df["bm_adjClose"])
    fn = lambda s, b: ((s[:, -1] / s[:, 0] - 1.0) - (b[:, -1] / b[:, 0] - 1.0)) * 100.0
    # `window` returns span `window + 1` prices.
    return to_series(window_apply([ps, pb], window + 1, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="excess_return",
    name="Excess return",
    group="market_relative",
    description="How many percentage points the stock beat (positive) or trailed (negative) the benchmark over the window.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose", "bm_adjClose"),
    direction="good",
    color="#67E8F9",
    value_format="pct",
    anchor=0.0,
    needs_benchmark=True,
    aliases=("relative return", "outperformance", "active return", "relative strength", "alpha vs benchmark"),
)
