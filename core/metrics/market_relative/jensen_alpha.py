"""Jensen's alpha versus the benchmark (annualized, %, no risk-free). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, centered_pair, safe_divide


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(mean(stock) - beta * mean(benchmark)) * 252 * 100."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        _, _, sxy, _, syy = centered_pair(x, y)
        beta = safe_divide(sxy, np.where(np.ptp(y, axis=1) > 0, syy, np.nan))
        return (x.mean(axis=1) - beta * y.mean(axis=1)) * TRADING_DAYS_PER_YEAR * 100.0

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="jensen_alpha",
    name="Jensen's alpha",
    group="market_relative",
    description="Annualized return the stock earned beyond what its beta to the benchmark explains, in percent. No risk-free rate is subtracted.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "bm_adjClose"),
    direction="good",
    color="#22D3EE",
    value_format="pct",
    anchor=0.0,
    needs_benchmark=True,
    aliases=("alpha", "jensen", "excess return over capm", "abnormal return"),
)
