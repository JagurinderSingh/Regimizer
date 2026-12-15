"""Downside beta versus the benchmark. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Beta computed only on the days the benchmark fell."""
    rs = simple_returns(positive(ohlc_df["adjClose"]))
    rb = simple_returns(positive(ohlc_df["bm_adjClose"]))
    def fn(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        down = y < 0
        k = down.sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            mx = np.where(down, x, 0.0).sum(axis=1) / k
            my = np.where(down, y, 0.0).sum(axis=1) / k
            dx, dy = np.where(down, x - mx[:, None], 0.0), np.where(down, y - my[:, None], 0.0)
            syy = (dy ** 2).sum(axis=1)
            beta = (dx * dy).sum(axis=1) / syy
        return np.where((k >= 3) & (syy > 0), beta, np.nan)

    return to_series(window_apply([rs, rb], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="downside_beta",
    name="Downside beta",
    group="market_relative",
    description="How much the stock moves per 1% fall in the benchmark, using only the benchmark's down days. Needs at least 3 of them.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose", "bm_adjClose"),
    direction="risk",
    color="#0891B2",
    value_format="ratio",
    anchor=1.0,
    needs_benchmark=True,
    aliases=("downside beta", "bear beta", "down market beta", "asymmetric beta"),
)
