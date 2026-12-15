"""Intraday return (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Compounded (close / open) over the window, minus 1, in percent."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    daily = np.log(c / o)
    return to_series(window_apply(daily, window, lambda x: np.expm1(x.sum(axis=1)) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="intraday_return",
    name="Intraday return",
    group="range_structure",
    description="Total return earned between each open and the same day's close over the window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="good",
    color="#F97316",
    value_format="pct",
    anchor=0.0,
    aliases=("intraday", "open to close", "day session return", "intraday drift"),
    uses_ohlc_range=True,
)
