"""Inside-day share (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Percentage of days whose high is below and low above the previous day's high and low."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    valid = ~(np.isnan(h) | np.isnan(low) | np.isnan(shifted(h, 1)) | np.isnan(shifted(low, 1)))
    inside = (h < shifted(h, 1)) & (low > shifted(low, 1))
    daily = np.where(valid, inside.astype(float), np.nan)
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="inside_day_share",
    name="Inside-day share",
    group="range_structure",
    description="Percentage of days that stayed entirely inside the previous day's range, a sign of consolidation.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#F97316",
    value_format="pct",
    aliases=("inside bar", "inside days", "consolidation", "narrow days"),
    uses_ohlc_range=True,
)
