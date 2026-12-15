"""Pain ratio. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Window return (%) / pain index (%), the pain index being the mean depth below the in-window peak."""
    price = positive(ohlc_df["adjClose"])

    def fn(x: np.ndarray) -> np.ndarray:
        growth = (x[:, -1] / x[:, 0] - 1.0) * 100.0
        pain = (1.0 - x / np.maximum.accumulate(x, axis=1)).mean(axis=1) * 100.0
        return safe_divide(growth, pain)

    return to_series(window_apply(price, window + 1, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="pain_ratio",
    name="Pain ratio",
    group="risk_adjusted",
    description="The window's return divided by how deep and how long prices sat below their peak on average (the pain index).",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#10B981",
    value_format="ratio",
    aliases=("pain", "return over pain"),
)
