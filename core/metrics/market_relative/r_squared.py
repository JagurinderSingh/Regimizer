"""R-squared against the benchmark. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, centered_pair


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Squared correlation of daily returns over the window (0 to 1)."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        _, _, sxy, sxx, syy = centered_pair(x, y)
        ok = (np.ptp(x, axis=1) > 0) & (np.ptp(y, axis=1) > 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            r2 = sxy ** 2 / (sxx * syy)
        return np.where(ok, np.clip(r2, 0.0, 1.0), np.nan)

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="r_squared",
    name="R-squared",
    group="market_relative",
    description="Share of the stock's daily variation explained by the benchmark. Near 1 means it mostly just follows the market.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "bm_adjClose"),
    direction="neutral",
    color="#67E8F9",
    value_format="ratio",
    needs_benchmark=True,
    aliases=("r2", "r squared", "systematic share", "explained variance"),
)
