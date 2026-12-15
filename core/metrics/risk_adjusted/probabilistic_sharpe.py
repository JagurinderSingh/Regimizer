"""Probabilistic Sharpe ratio (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from scipy.special import ndtr

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, sample_excess_kurt, sample_skew, simple_returns, to_series, varies, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Chance, in percent, that the true Sharpe ratio is above zero (Bailey and Lopez de Prado).

    PSR = Phi(SR * sqrt(n - 1) / sqrt(1 - S * SR + (K - 1) / 4 * SR^2)), with the per-day SR,
    sample skewness S and (non-excess) kurtosis K of the window's returns.
    """
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        s, k = sample_skew(x), sample_excess_kurt(x) + 3.0
        with np.errstate(divide="ignore", invalid="ignore"):
            sr = x.mean(axis=1) / x.std(axis=1, ddof=1)
            radicand = 1.0 - s * sr + (k - 1.0) / 4.0 * sr ** 2
            z = sr * np.sqrt(x.shape[1] - 1) / np.sqrt(radicand)
        return np.where(varies(x) & (radicand > 0), ndtr(z) * 100.0, np.nan)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="probabilistic_sharpe",
    name="Probabilistic Sharpe ratio",
    group="risk_adjusted",
    description="The probability, in percent, that the window's Sharpe ratio is genuinely above zero once skewness and fat tails are accounted for.",
    compute=compute,
    min_window=4,
    required_columns=("adjClose",),
    direction="good",
    color="#15803D",
    value_format="pct",
    anchor=50.0,
    aliases=("psr", "sharpe probability", "sharpe confidence"),
)
