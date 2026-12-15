"""Candle body ratio. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of abs(close - open) / (high - low) over the window (0 to 1)."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = safe_divide(np.abs(c - o), h - low)
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 1.0), ohlc_df.index)


SPEC = MetricSpec(
    id="body_ratio",
    name="Candle body ratio",
    group="range_structure",
    description="How much of the daily range is real body (open to close) rather than wicks. Near 1 means decisive days.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#F59E0B",
    value_format="ratio",
    aliases=("candle body", "body size", "real body", "decisive days"),
    uses_ohlc_range=True,
)
