"""Average Directional Index (Wilder). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import (
    WARMUP_WINDOWS,
    blank_leading,
    directional_indicators,
    positive,
    to_series,
    wilder,
)


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Wilder smoothing of DX = 100 * abs(+DI - -DI) / (+DI + -DI), all over `window` days."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    plus_di, minus_di = directional_indicators(h, low, c, window)
    total = plus_di + minus_di
    with np.errstate(divide="ignore", invalid="ignore"):
        dx = np.where(total > 0, 100.0 * np.abs(plus_di - minus_di) / total, np.where(np.isnan(total), np.nan, 0.0))
    return to_series(blank_leading(wilder(dx, window), WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="adx",
    name="Average Directional Index (ADX)",
    group="trend_momentum",
    description="How strong the prevailing trend is, up or down, from 0 to 100. Above 25 is often read as a trending market. The first three windows are blank while it settles.",
    compute=compute,
    min_window=2,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#115E59",
    value_format="number",
    aliases=("adx", "directional index", "trend strength", "wilder"),
    uses_ohlc_range=True,
    window_local=False,
    range_mask_windows=3,
)
