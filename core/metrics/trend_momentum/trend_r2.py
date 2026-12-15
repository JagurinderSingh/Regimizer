"""R-squared of the log-price trend line. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import log_trend, positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Share of the variation in ln(price) over the window explained by a straight trend line (0 to 1)."""
    price = positive(ohlc_df["adjClose"])

    def fn(x: np.ndarray) -> np.ndarray:
        _, sse, syy, _ = log_trend(x)
        return 1.0 - safe_divide(sse, syy)

    return to_series(window_apply(price, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="trend_r2",
    name="Trend R²",
    group="trend_momentum",
    description="How straight the price path is over the window: 1 is a perfect line, near 0 is directionless noise.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose",),
    direction="neutral",
    color="#99F6E4",
    value_format="ratio",
    aliases=("r squared trend", "trend quality", "linearity", "trend fit", "regression r2"),
)
