"""t-statistic of the log-price trend slope. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import log_trend, positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """slope / standard error of the least-squares line through ln(price) over the window's closes."""
    price = positive(ohlc_df["adjClose"])

    def fn(x: np.ndarray) -> np.ndarray:
        slope, sse, _, stt = log_trend(x)
        n = x.shape[1]
        with np.errstate(divide="ignore", invalid="ignore"):
            se = np.sqrt(sse / (n - 2) / stt)
            t = slope / se
        return np.where(sse > 0, t, np.nan)

    return to_series(window_apply(price, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="trend_slope_tstat",
    name="Trend slope t-statistic",
    group="trend_momentum",
    description="How statistically clear the direction of the price trend is over the window. Beyond ±2 is usually read as a real trend.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose",),
    direction="good",
    color="#0F766E",
    value_format="number",
    anchor=0.0,
    aliases=("trend significance", "regression t stat", "slope t", "trend strength"),
)
