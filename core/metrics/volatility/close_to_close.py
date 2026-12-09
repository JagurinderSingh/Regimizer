"""Close-to-close annualized rolling volatility (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Sample std-dev of daily adjClose returns over `window` returns, annualized, in percent."""
    price = ohlc_df["adjClose"]
    daily_returns = price / price.shift(1) - 1
    return daily_returns.rolling(window=window).std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100


SPEC = MetricSpec(
    id="close_to_close_vol",
    name="Volatility (close-to-close)",
    group="volatility",
    description="Annualized standard deviation of daily adjusted-close returns over the rolling window, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#F59E0B",
    value_format="pct",
    aliases=("volatility", "vol", "realized volatility", "historical volatility", "hv"),
    raw_column="rolling_{window}d_volatility_pct",
    percentile_column="rolling_{window}d_volatility_percentile",
)
