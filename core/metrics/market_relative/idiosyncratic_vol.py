"""Idiosyncratic volatility versus the benchmark (annualized, %). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, centered_pair


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Standard deviation of the regression residuals (stock on benchmark), annualized, in percent."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        _, _, sxy, sxx, syy = centered_pair(x, y)
        n = x.shape[1]
        with np.errstate(divide="ignore", invalid="ignore"):
            sse = np.maximum(sxx - sxy ** 2 / syy, 0.0)
            vol = np.sqrt(sse / (n - 2)) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0
        return np.where(np.ptp(y, axis=1) > 0, vol, np.nan)

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="idiosyncratic_vol",
    name="Idiosyncratic volatility",
    group="market_relative",
    description="The part of the stock's volatility the benchmark does not explain, annualized, in percent.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "bm_adjClose"),
    direction="risk",
    color="#155E75",
    value_format="pct",
    needs_benchmark=True,
    aliases=("idiosyncratic", "residual volatility", "specific risk", "unsystematic risk", "residual risk"),
)
