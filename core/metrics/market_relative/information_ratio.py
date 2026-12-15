"""Information ratio versus the benchmark (annualized). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, safe_divide


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(stock - benchmark) / std(stock - benchmark) * sqrt(252)."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        d = x - y
        return safe_divide(d.mean(axis=1), np.where(np.ptp(d, axis=1) > 0, d.std(axis=1, ddof=1), np.nan)) * np.sqrt(
            TRADING_DAYS_PER_YEAR
        )

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="information_ratio",
    name="Information ratio",
    group="market_relative",
    description="Return earned over the benchmark per unit of tracking error, annualized. Higher means more consistent outperformance.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose", "bm_adjClose"),
    direction="good",
    color="#06B6D4",
    value_format="ratio",
    anchor=0.0,
    needs_benchmark=True,
    aliases=("ir", "information ratio", "active return per risk", "alpha per risk"),
)
