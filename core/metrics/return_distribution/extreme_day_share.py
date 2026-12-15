"""Share of days more than two standard deviations from the mean (%). Raw metric only."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, varies, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Share of the window's returns with abs(r - mean) > 2 * sample std, in percent."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        d = np.abs(x - x.mean(axis=1, keepdims=True))
        share = (d > 2.0 * x.std(axis=1, ddof=1, keepdims=True)).mean(axis=1) * 100.0
        return np.where(varies(x), share, np.nan)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="extreme_day_share",
    name="Extreme-day share (beyond 2σ)",
    group="return_distribution",
    description="Percentage of days in the window that moved more than two standard deviations from the average. About 4.6% for a bell curve.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose",),
    direction="risk",
    color="#06B6D4",
    value_format="pct",
    aliases=("outlier days", "2 sigma days", "tail days", "extreme days"),
)
