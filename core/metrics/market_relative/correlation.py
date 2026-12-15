"""Correlation with the benchmark. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply, centered_pair


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Pearson correlation of daily returns over the window."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        _, _, sxy, sxx, syy = centered_pair(x, y)
        ok = (np.ptp(x, axis=1) > 0) & (np.ptp(y, axis=1) > 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            corr = sxy / np.sqrt(sxx * syy)
        return np.where(ok, np.clip(corr, -1.0, 1.0), np.nan)

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="correlation",
    name="Correlation",
    group="market_relative",
    description="How closely the stock's daily moves follow the benchmark's, from -1 to 1.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "bm_adjClose"),
    direction="neutral",
    color="#22D3EE",
    value_format="ratio",
    anchor=0.0,
    needs_benchmark=True,
    aliases=("correlation", "co-movement", "tracks the market", "benchmark correlation"),
)
