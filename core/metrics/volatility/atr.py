"""Average True Range (Wilder), in price units. Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import WARMUP_WINDOWS, blank_leading, positive, to_series, true_range, wilder


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Wilder-smoothed true range of the adjusted prices (seed = mean of the first `window` true ranges)."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    atr = wilder(true_range(h, low, c), window)
    return to_series(blank_leading(atr, WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="atr",
    name="Average true range (ATR)",
    group="volatility",
    description="Wilder's average of the daily true range, in adjusted price units. The first three windows are blank while it settles.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#D97706",
    value_format="number",
    aliases=("average true range", "true range", "atr"),
    uses_ohlc_range=True,
    window_local=False,
    range_mask_windows=3,
)
