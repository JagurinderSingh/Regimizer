"""Average daily range (% of close). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of (high - low) / close over the window, in percent."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = safe_divide(h - low, c)
    return to_series(window_apply(daily, window, lambda x: x.mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="avg_daily_range_pct",
    name="Average daily range",
    group="range_structure",
    description="Average distance between each day's high and low, as a percentage of the close.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#F97316",
    value_format="pct",
    aliases=("average range", "daily range", "intraday range", "high low range"),
    uses_ohlc_range=True,
)
