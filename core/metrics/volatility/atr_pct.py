"""Average True Range as a percentage of price (Wilder). Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import WARMUP_WINDOWS, blank_leading, positive, safe_divide, to_series, true_range, wilder


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """ATR / adjusted close * 100, so values are comparable across years and price levels."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    atr_pct = safe_divide(wilder(true_range(h, low, c), window), c) * 100.0
    return to_series(blank_leading(atr_pct, WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="atr_pct",
    name="ATR (% of price)",
    group="volatility",
    description="Average true range as a percentage of the adjusted close. The first three windows are blank while it settles.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#B45309",
    value_format="pct",
    aliases=("atr percent", "normalized atr", "atrp"),
    uses_ohlc_range=True,
    window_local=False,
    range_mask_windows=3,
)
