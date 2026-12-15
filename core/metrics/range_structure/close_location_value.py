"""Close location value. Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of ((close - low) - (high - close)) / (high - low) over the window (-1 to 1)."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = safe_divide((c - low) - (h - c), h - low)
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 1.0), ohlc_df.index)


SPEC = MetricSpec(
    id="close_location_value",
    name="Close location value",
    group="range_structure",
    description="Where days tend to close inside their range: near +1 at the high, near -1 at the low, 0 in the middle.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#FDBA74",
    value_format="ratio",
    anchor=0.0,
    aliases=("clv", "close position", "close in range", "closing strength"),
    uses_ohlc_range=True,
)
