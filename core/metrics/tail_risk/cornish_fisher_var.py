"""Cornish-Fisher Value at Risk, 95% (positive loss, %). Raw metric only."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import Z_05, positive, sample_excess_kurt, sample_skew, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """-(mean + std * z_cf), z_cf = z + (z^2-1)S/6 + (z^3-3z)K/24 - (2z^3-5z)S^2/36, z = -1.6449."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        s, k = sample_skew(x), sample_excess_kurt(x)
        z = Z_05
        z_cf = z + (z ** 2 - 1) * s / 6 + (z ** 3 - 3 * z) * k / 24 - (2 * z ** 3 - 5 * z) * s ** 2 / 36
        return -(x.mean(axis=1) + x.std(axis=1, ddof=1) * z_cf) * 100.0

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="cornish_fisher_var",
    name="Value at Risk 95% (Cornish-Fisher)",
    group="tail_risk",
    description="A 95% Value at Risk adjusted for the window's skewness and fat tails, as a positive percentage.",
    compute=compute,
    min_window=4,
    required_columns=("adjClose",),
    direction="risk",
    color="#FB7185",
    value_format="pct",
    aliases=("cf var", "modified var", "adjusted var", "cornish fisher"),
)
