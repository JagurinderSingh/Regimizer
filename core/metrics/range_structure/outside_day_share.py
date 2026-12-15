"""Outside-day share (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Percentage of days whose high is above and low below the previous day's high and low."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    valid = ~(np.isnan(h) | np.isnan(low) | np.isnan(shifted(h, 1)) | np.isnan(shifted(low, 1)))
    outside = (h > shifted(h, 1)) & (low < shifted(low, 1))
    daily = np.where(valid, outside.astype(float), np.nan)
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="outside_day_share",
    name="Outside-day share",
    group="range_structure",
    description="Percentage of days that swept beyond both the previous day's high and low, a sign of volatile, indecisive trading.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#EA580C",
    value_format="pct",
    aliases=("outside bar", "outside days", "engulfing range", "expansion days"),
    uses_ohlc_range=True,
)
