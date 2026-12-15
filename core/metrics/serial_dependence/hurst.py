"""Hurst exponent by rescaled-range (R/S) analysis. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import ols_slope, positive, simple_returns, to_series, window_apply

MIN_BLOCK = 8


def _block_sizes(n: int) -> list[int]:
    sizes, s = [], MIN_BLOCK
    while s <= n // 2:
        sizes.append(s)
        s *= 2
    return sizes


def _rescaled_range(x: np.ndarray, size: int) -> np.ndarray:
    """Mean R/S over the non-overlapping blocks of `size` (the most recent ones); NaN if every block is flat."""
    m, n = x.shape
    blocks = x[:, n - (n // size) * size:].reshape(m, n // size, size)
    dev = blocks - blocks.mean(axis=2, keepdims=True)
    cum = np.cumsum(dev, axis=2)
    spread = cum.max(axis=2) - cum.min(axis=2)
    sd = blocks.std(axis=2, ddof=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = np.where(sd > 0, spread / sd, np.nan)
    with np.errstate(all="ignore"):
        counted = (~np.isnan(rs)).sum(axis=1)
        return np.where(counted > 0, np.nansum(rs, axis=1) / np.maximum(counted, 1), np.nan)


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Slope of ln(mean R/S) against ln(block size), for block sizes 8, 16, 32, ... up to half the window."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    sizes = _block_sizes(window)
    if len(sizes) < 2:
        return to_series(np.full(len(r), np.nan), ohlc_df.index)
    log_sizes = np.log(np.array(sizes, dtype="float64"))

    def fn(x: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            log_rs = np.log(np.stack([_rescaled_range(x, s) for s in sizes], axis=1))
        log_rs[~np.isfinite(log_rs)] = np.nan
        return ols_slope(log_sizes, log_rs)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="hurst",
    name="Hurst exponent",
    group="serial_dependence",
    description="Memory of the return series: about 0.5 is a random walk, above 0.5 trending, below 0.5 mean-reverting.",
    compute=compute,
    min_window=32,
    required_columns=("adjClose",),
    direction="neutral",
    color="#8B5CF6",
    value_format="ratio",
    anchor=0.5,
    aliases=("hurst", "rescaled range", "long memory", "persistence", "r/s"),
)
