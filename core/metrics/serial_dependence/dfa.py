"""Detrended fluctuation analysis exponent. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import ols_slope, positive, simple_returns, to_series, window_apply

MIN_BOX = 4


def _box_sizes(n: int) -> list[int]:
    sizes, s = [], MIN_BOX
    while s <= n // 4:
        sizes.append(s)
        s *= 2
    return sizes


def _fluctuation(profile: np.ndarray, size: int) -> np.ndarray:
    """Root-mean-square distance of the profile from a straight line fitted in each box of `size` (the most recent boxes)."""
    m, n = profile.shape
    boxes = profile[:, n - (n // size) * size:].reshape(m, n // size, size)
    t = np.arange(size, dtype="float64")
    t -= t.mean()
    y = boxes - boxes.mean(axis=2, keepdims=True)
    sse = (y ** 2).sum(axis=2) - (y * t).sum(axis=2) ** 2 / (t ** 2).sum()
    return np.sqrt(np.maximum(sse, 0.0).mean(axis=1) / size)


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Slope of ln(fluctuation) against ln(box size) for box sizes 4, 8, 16, ... up to a quarter of the window."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    sizes = _box_sizes(window)
    if len(sizes) < 2:
        return to_series(np.full(len(r), np.nan), ohlc_df.index)
    log_sizes = np.log(np.array(sizes, dtype="float64"))

    def fn(x: np.ndarray) -> np.ndarray:
        profile = np.cumsum(x - x.mean(axis=1, keepdims=True), axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            log_f = np.log(np.stack([_fluctuation(profile, s) for s in sizes], axis=1))
        log_f[~np.isfinite(log_f)] = np.nan
        return ols_slope(log_sizes, log_f)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="dfa",
    name="DFA exponent",
    group="serial_dependence",
    description="Detrended fluctuation analysis: about 0.5 means no memory, above 0.5 persistent trends, below 0.5 reversals.",
    compute=compute,
    min_window=32,
    required_columns=("adjClose",),
    direction="neutral",
    color="#9333EA",
    value_format="ratio",
    anchor=0.5,
    aliases=("detrended fluctuation", "scaling exponent", "long memory", "persistence"),
)
