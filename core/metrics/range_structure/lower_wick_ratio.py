"""Lower wick ratio. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of (min(open, close) - low) / (high - low) over the window (0 to 1)."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = safe_divide(np.minimum(o, c) - low, h - low)
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 1.0), ohlc_df.index)


SPEC = MetricSpec(
    id="lower_wick_ratio",
    name="Lower wick ratio",
    group="range_structure",
    description="How much of the daily range is a shadow below the body, a sign of buying support at the lows.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#FB923C",
    value_format="ratio",
    aliases=("lower shadow", "lower wick", "buying support", "rejection at lows"),
    uses_ohlc_range=True,
)
