"""Relative volume (RVOL). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import non_negative, safe_divide, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Today's volume / the average volume of the `window` days before today."""
    volume = non_negative(ohlc_df["adjVolume"])
    prior_mean = window_apply(shifted(volume, 1), window, lambda x: x.mean(axis=1))
    return to_series(safe_divide(volume, prior_mean), ohlc_df.index)


SPEC = MetricSpec(
    id="relative_volume",
    name="Relative volume (RVOL)",
    group="volume_liquidity",
    description="Today's volume as a multiple of the average over the window before it. 2 means twice the usual volume.",
    compute=compute,
    min_window=1,
    required_columns=("adjVolume",),
    direction="neutral",
    color="#C026D3",
    value_format="ratio",
    anchor=1.0,
    aliases=("rvol", "volume ratio", "volume spike", "unusual volume"),
)
