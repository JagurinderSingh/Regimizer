"""Upper wick ratio. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of (high - max(open, close)) / (high - low) over the window (0 to 1)."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = safe_divide(h - np.maximum(o, c), h - low)
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 1.0), ohlc_df.index)


SPEC = MetricSpec(
    id="upper_wick_ratio",
    name="Upper wick ratio",
    group="range_structure",
    description="How much of the daily range is a shadow above the body, a sign of selling pressure at the highs.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#EA580C",
    value_format="ratio",
    aliases=("upper shadow", "upper wick", "rejection at highs", "selling pressure"),
    uses_ohlc_range=True,
)
