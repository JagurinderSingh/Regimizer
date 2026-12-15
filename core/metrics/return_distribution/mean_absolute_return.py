"""Average absolute daily return (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(abs(r)) over the window, in percent per day."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: np.abs(x).mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="mean_absolute_return",
    name="Average daily move",
    group="return_distribution",
    description="Average size of a daily move, up or down, over the window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#67E8F9",
    value_format="pct",
    aliases=("mean absolute return", "average absolute return", "typical move", "average range"),
)
