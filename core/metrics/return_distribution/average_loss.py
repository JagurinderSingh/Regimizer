"""Average loss on down days (%, positive). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of the absolute negative daily returns in the window, in percent. Blank without a down day."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        down = x < 0
        return safe_divide(np.where(down, -x, 0.0).sum(axis=1) * 100.0, down.sum(axis=1))

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="average_loss",
    name="Average loss",
    group="return_distribution",
    description="Average size of the down days in the window, as a positive percentage.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#0891B2",
    value_format="pct",
    aliases=("average loss", "mean loss", "average down day"),
)
