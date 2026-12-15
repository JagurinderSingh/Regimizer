"""Tail ratio of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """95th percentile of returns / abs(5th percentile) (linear-interpolated percentiles)."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        p95, p05 = np.percentile(x, [95, 5], axis=1)
        return safe_divide(p95, np.abs(p05))

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="tail_ratio",
    name="Tail ratio",
    group="return_distribution",
    description="Size of the best 5% of days relative to the worst 5%. Above 1 means the right tail is fatter.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#0369A1",
    value_format="ratio",
    aliases=("right tail vs left tail", "p95 p5"),
)
