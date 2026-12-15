"""Treynor ratio versus the benchmark (annualized, no risk-free). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, centered_pair, safe_divide


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(stock) * 252 * 100 / beta."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        _, _, sxy, _, syy = centered_pair(x, y)
        beta = safe_divide(sxy, np.where(np.ptp(y, axis=1) > 0, syy, np.nan))
        return safe_divide(x.mean(axis=1) * TRADING_DAYS_PER_YEAR * 100.0, beta)

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="treynor",
    name="Treynor ratio",
    group="market_relative",
    description="Annualized return per unit of market risk (beta), in percent. No risk-free rate is subtracted.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "bm_adjClose"),
    direction="good",
    color="#0891B2",
    value_format="pct",
    needs_benchmark=True,
    aliases=("treynor", "return per beta", "reward to volatility"),
)
