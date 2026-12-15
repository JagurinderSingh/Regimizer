"""Beta versus the benchmark. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, centered_pair, safe_divide


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """cov(stock, benchmark) / var(benchmark) over the window's daily returns."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        _, _, sxy, _, syy = centered_pair(x, y)
        return safe_divide(sxy, np.where(np.ptp(y, axis=1) > 0, syy, np.nan))

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="beta",
    name="Beta",
    group="market_relative",
    description="How much the stock moves for each 1% move in the benchmark. Above 1 amplifies the market, below 1 dampens it.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "bm_adjClose"),
    direction="neutral",
    color="#06B6D4",
    value_format="ratio",
    anchor=1.0,
    needs_benchmark=True,
    aliases=("market sensitivity", "systematic risk", "capm beta", "beta"),
)
