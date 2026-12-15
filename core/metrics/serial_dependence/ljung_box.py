"""Ljung-Box statistic of daily returns (10 lags). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, varies, window_apply

LAGS = 10


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Q = n (n + 2) * sum over k = 1..10 of rho_k^2 / (n - k), with the usual sample autocorrelations."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        n = x.shape[1]
        d = x - x.mean(axis=1, keepdims=True)
        denom = (d ** 2).sum(axis=1)
        q = np.zeros(len(x))
        with np.errstate(divide="ignore", invalid="ignore"):
            for k in range(1, LAGS + 1):
                rho = (d[:, k:] * d[:, :-k]).sum(axis=1) / denom
                q += rho ** 2 / (n - k)
        return np.where(varies(x), n * (n + 2) * q, np.nan)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="ljung_box",
    name="Ljung-Box statistic (10 lags)",
    group="serial_dependence",
    description="Combined strength of the correlations between a day's return and the previous 10 days. Larger means returns are less random.",
    compute=compute,
    min_window=LAGS + 1,
    required_columns=("adjClose",),
    direction="neutral",
    color="#6366F1",
    value_format="number",
    aliases=("ljung box", "portmanteau", "autocorrelation test", "q statistic"),
)
