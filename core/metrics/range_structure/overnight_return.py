"""Overnight return (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Compounded (open / previous close) over the window, minus 1, in percent."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = np.log(o / shifted(c, 1))
    return to_series(window_apply(daily, window, lambda x: np.expm1(x.sum(axis=1)) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="overnight_return",
    name="Overnight return",
    group="range_structure",
    description="Total return earned between each close and the next open over the window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="good",
    color="#FB923C",
    value_format="pct",
    anchor=0.0,
    aliases=("overnight", "close to open", "gap return", "overnight drift"),
    uses_ohlc_range=True,
)
