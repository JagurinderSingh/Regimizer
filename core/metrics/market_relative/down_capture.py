"""Down-market capture ratio. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Geometric mean stock return / geometric mean benchmark return on the benchmark's down days, in percent."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        sel = y < 0
        k = sel.sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            g_stock = np.expm1(np.where(sel, np.log1p(x), 0.0).sum(axis=1) / k)
            g_bench = np.expm1(np.where(sel, np.log1p(y), 0.0).sum(axis=1) / k)
            ratio = g_stock / g_bench * 100.0
        return np.where(k >= 1, ratio, np.nan)

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="down_capture",
    name="Down capture",
    group="market_relative",
    description="How much of the benchmark's losses the stock took on days the benchmark fell. Below 100% means it fell less.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose", "bm_adjClose"),
    direction="risk",
    color="#0284C7",
    value_format="pct",
    anchor=100.0,
    needs_benchmark=True,
    aliases=("downside capture", "down market capture", "bear capture"),
)
