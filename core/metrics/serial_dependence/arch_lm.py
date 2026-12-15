"""Engle's ARCH-LM statistic (5 lags). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, varies, window_apply

LAGS = 5


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(n - 5) * R^2 of regressing the squared de-meaned returns on a constant and their own 5 lags."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        n = x.shape[1]
        y = (x - x.mean(axis=1, keepdims=True)) ** 2
        target = y[:, LAGS:]
        design = np.stack(
            [np.ones_like(target)] + [y[:, LAGS - j: n - j] for j in range(1, LAGS + 1)], axis=2
        )  # (rows, n - 5, 6)
        # Pseudo-inverse of the design itself (not of X'X, which squares the condition number): windows with
        # many tied returns have nearly collinear lags, and this stays accurate where the normal equations do not.
        beta = np.einsum("mki,mi->mk", np.linalg.pinv(design), target)
        fitted = np.einsum("mik,mk->mi", design, beta)
        sse = ((target - fitted) ** 2).sum(axis=1)
        sst = ((target - target.mean(axis=1, keepdims=True)) ** 2).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            r2 = 1.0 - sse / sst
        return np.where(varies(target) & varies(x), (n - LAGS) * np.clip(r2, 0.0, 1.0), np.nan)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="arch_lm",
    name="ARCH-LM statistic (5 lags)",
    group="serial_dependence",
    description="Engle's test for volatility clustering: how well the last 5 days' squared returns predict today's. Larger means stronger clustering.",
    compute=compute,
    min_window=LAGS + 7,
    required_columns=("adjClose",),
    direction="neutral",
    color="#4F46E5",
    value_format="number",
    aliases=("arch test", "engle", "heteroskedasticity", "volatility clustering test", "lagrange multiplier"),
)
