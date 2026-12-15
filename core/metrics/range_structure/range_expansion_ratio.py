"""Range expansion ratio. Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Today's high-low range / the average range of the `window` days before today."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    day_range = h - low
    prior = window_apply(shifted(day_range, 1), window, lambda x: x.mean(axis=1))
    return to_series(safe_divide(day_range, prior), ohlc_df.index)


SPEC = MetricSpec(
    id="range_expansion_ratio",
    name="Range expansion ratio",
    group="range_structure",
    description="Today's high-low range as a multiple of the average range over the window before it. 2 means a day twice as wide as usual.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#FB923C",
    value_format="ratio",
    anchor=1.0,
    aliases=("range expansion", "wide range day", "range spike", "expansion"),
    uses_ohlc_range=True,
)
