"""Historical Value at Risk, 95% (positive loss, %). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """-(5th percentile of the window's daily returns), in percent (linear-interpolated percentile)."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: -np.percentile(x, 5, axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="var_95",
    name="Value at Risk 95% (historical)",
    group="tail_risk",
    description="The daily loss that was exceeded on only 5% of days in the window, as a positive percentage.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#EF4444",
    value_format="pct",
    aliases=("var", "value at risk", "var 95", "historical var"),
)
