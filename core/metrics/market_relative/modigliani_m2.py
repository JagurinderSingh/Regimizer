"""Modigliani M-squared (annualized, %, no risk-free). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, safe_divide


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(stock) / std(stock) * std(benchmark) * 252 * 100."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        sd_x = np.where(np.ptp(x, axis=1) > 0, x.std(axis=1, ddof=1), np.nan)
        return safe_divide(x.mean(axis=1), sd_x) * y.std(axis=1, ddof=1) * TRADING_DAYS_PER_YEAR * 100.0

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="modigliani_m2",
    name="Modigliani M²",
    group="market_relative",
    description="The annualized return the stock would have earned had it carried exactly the benchmark's volatility, in percent. Comparable directly with the benchmark's own return.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose", "bm_adjClose"),
    direction="good",
    color="#0EA5E9",
    value_format="pct",
    needs_benchmark=True,
    aliases=("m2", "m squared", "risk adjusted return", "modigliani"),
)
