"""Annualized rolling volume. Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean split-adjusted daily volume over `window` rows, times trading days per year."""
    return ohlc_df["adjVolume"].rolling(window=window).mean() * TRADING_DAYS_PER_YEAR


# Ranked against the whole history to match the current app. Volume trends upward over the
# years, so a trailing lookback (RankPolicy(lookback=756)) is worth considering later; that
# changes the numbers, so it is a deliberate decision and not made here.
SPEC = MetricSpec(
    id="volume",
    name="Volume (annualized)",
    group="volume_liquidity",
    description="Average daily split-adjusted share volume over the rolling window, annualized.",
    compute=compute,
    min_window=1,
    required_columns=("adjVolume",),
    direction="neutral",
    color="#D946EF",
    value_format="compact",
    aliases=("volume", "annualized volume", "shares traded"),
    raw_column="rolling_{window}d_annualized_volume",
    percentile_column="rolling_{window}d_volume_percentile",
)
