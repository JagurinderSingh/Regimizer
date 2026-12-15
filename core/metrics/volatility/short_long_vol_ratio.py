"""Short-term to long-term volatility ratio, fixed 20 / 60 days. Raw metric only."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply

SHORT, LONG = 20, 60


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """std(last 20 returns) / std(last 60 returns). The window only has to be at least 60; it does not change the value."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        return safe_divide(x[:, -SHORT:].std(axis=1, ddof=1), x.std(axis=1, ddof=1))

    return to_series(window_apply(r, LONG, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="short_long_vol_ratio",
    name="Volatility ratio (20d / 60d)",
    group="volatility",
    description="Last 20 days' volatility divided by the last 60 days'. Above 1 means volatility is rising.",
    compute=compute,
    min_window=LONG,
    required_columns=("adjClose",),
    direction="risk",
    color="#FDE68A",
    value_format="ratio",
    anchor=1.0,
    aliases=("volatility ratio", "vol ratio", "short long volatility", "volatility term structure"),
    window_independent=True,
    fixed_label="fixed 20/60",
    raw_column="short_long_vol_ratio_20_60",
    percentile_column="short_long_vol_ratio_20_60_percentile",
)
