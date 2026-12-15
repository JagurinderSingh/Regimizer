"""Jarque-Bera normality statistic of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, varies, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """n / 6 * (S^2 + (K - 3)^2 / 4), with S and K the population skewness and kurtosis of the window."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        d = x - x.mean(axis=1, keepdims=True)
        m2, m3, m4 = (d ** 2).mean(axis=1), (d ** 3).mean(axis=1), (d ** 4).mean(axis=1)
        ok = varies(x)
        with np.errstate(divide="ignore", invalid="ignore"):
            skew, kurt = m3 / m2 ** 1.5, m4 / m2 ** 2
            stat = window / 6.0 * (skew ** 2 + (kurt - 3.0) ** 2 / 4.0)
        return np.where(ok, stat, np.nan)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="jarque_bera",
    name="Jarque-Bera statistic",
    group="return_distribution",
    description="How far the shape of daily returns is from a bell curve (skewness and tails together). Larger means less normal.",
    compute=compute,
    min_window=4,
    required_columns=("adjClose",),
    direction="neutral",
    color="#38BDF8",
    value_format="number",
    aliases=("jb", "normality", "normality test"),
)
