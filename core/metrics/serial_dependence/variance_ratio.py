"""Lo-MacKinlay variance ratio (5-day). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply

Q = 5


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """VR(5) = sigma_c^2 / sigma_a^2 with overlapping 5-day sums and the Lo-MacKinlay unbiased estimators."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        n = x.shape[1]
        d = x - x.mean(axis=1, keepdims=True)
        sigma_a = (d ** 2).sum(axis=1) / (n - 1)
        cum = np.concatenate([np.zeros((len(x), 1)), np.cumsum(d, axis=1)], axis=1)
        q_sums = cum[:, Q:] - cum[:, :-Q]  # the n - Q + 1 overlapping 5-day sums, minus Q times the mean
        m = Q * (n - Q + 1) * (1.0 - Q / n)
        return safe_divide((q_sums ** 2).sum(axis=1) / m, sigma_a)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="variance_ratio",
    name="Variance ratio (5-day)",
    group="serial_dependence",
    description="Variance of 5-day returns relative to 5 times the daily variance. Above 1 suggests trending, below 1 suggests mean reversion.",
    compute=compute,
    min_window=10,
    required_columns=("adjClose",),
    direction="neutral",
    color="#7C3AED",
    value_format="ratio",
    anchor=1.0,
    aliases=("vr", "lo mackinlay", "random walk test", "mean reversion"),
)
