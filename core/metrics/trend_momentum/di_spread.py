"""Directional-indicator spread, +DI minus -DI (Wilder). Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import WARMUP_WINDOWS, blank_leading, directional_indicators, positive, to_series


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """+DI - -DI, in points (-100 to 100), Wilder-smoothed over `window` days."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    plus_di, minus_di = directional_indicators(h, low, c, window)
    return to_series(blank_leading(plus_di - minus_di, WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="di_spread",
    name="Directional spread (+DI − −DI)",
    group="trend_momentum",
    description="Which side is winning: positive when upward moves dominate, negative when downward moves do. The first three windows are blank while it settles.",
    compute=compute,
    min_window=2,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="good",
    color="#2DD4BF",
    value_format="number",
    anchor=0.0,
    aliases=("di", "plus di", "minus di", "directional movement", "dmi"),
    uses_ohlc_range=True,
    window_local=False,
    range_mask_windows=3,
)
