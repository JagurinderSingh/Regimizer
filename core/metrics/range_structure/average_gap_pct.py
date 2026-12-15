"""Average overnight gap (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of (open / previous close - 1) over the window, in percent."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = o / shifted(c, 1) - 1.0
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="average_gap_pct",
    name="Average overnight gap",
    group="range_structure",
    description="Average gap between yesterday's close and today's open, in percent. Positive means opens tend to be higher.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#FDBA74",
    value_format="pct",
    anchor=0.0,
    aliases=("gap", "gap size", "opening gap", "overnight gap"),
    uses_ohlc_range=True,
)
