"""Short-term to long-term volume ratio, fixed 5 / 20 days. Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import non_negative, safe_divide, to_series, window_apply

SHORT, LONG = 5, 20


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(last 5 days' volume) / mean(last 20 days' volume). The window only has to be at least 20; it does not change the value."""
    volume = non_negative(ohlc_df["adjVolume"])
    fn = lambda x: safe_divide(x[:, -SHORT:].mean(axis=1), x.mean(axis=1))
    return to_series(window_apply(volume, LONG, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="volume_ratio_5_20",
    name="Volume ratio (5d / 20d)",
    group="volume_liquidity",
    description="Average volume of the last 5 days divided by the last 20 days'. Above 1 means trading is picking up.",
    compute=compute,
    min_window=LONG,
    required_columns=("adjVolume",),
    direction="neutral",
    color="#A21CAF",
    value_format="ratio",
    anchor=1.0,
    aliases=("volume trend", "short long volume", "volume momentum", "volume surge"),
    window_independent=True,
    fixed_label="fixed 5/20",
    raw_column="volume_ratio_5_20",
    percentile_column="volume_ratio_5_20_percentile",
)
