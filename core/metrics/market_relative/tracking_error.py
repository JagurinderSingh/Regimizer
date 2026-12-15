"""Tracking error versus the benchmark (annualized, %). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Sample standard deviation of (stock return - benchmark return), annualized, in percent."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    fn = lambda x, y: (x - y).std(axis=1, ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0
    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="tracking_error",
    name="Tracking error",
    group="market_relative",
    description="How much the stock's returns wander away from the benchmark's, annualized, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose", "bm_adjClose"),
    direction="risk",
    color="#0E7490",
    value_format="pct",
    needs_benchmark=True,
    aliases=("active risk", "tracking error", "te", "deviation from benchmark"),
)
