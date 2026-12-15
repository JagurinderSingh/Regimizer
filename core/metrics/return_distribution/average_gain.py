"""Average gain on up days (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of the positive daily returns in the window, in percent. Blank without an up day."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        up = x > 0
        return safe_divide(np.where(up, x, 0.0).sum(axis=1) * 100.0, up.sum(axis=1))

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="average_gain",
    name="Average gain",
    group="return_distribution",
    description="Average size of the up days in the window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#22D3EE",
    value_format="pct",
    aliases=("average win", "mean gain", "average up day"),
)
