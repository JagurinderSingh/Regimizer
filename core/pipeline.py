"""The only entry point the UI uses: OHLCV + metric id + window -> tidy DataFrame.

    date | <raw column> | <percentile column>

Column names come from each metric's MetricSpec (the three existing metrics keep the names the
app and the ZIP export already use). Flow: validate -> metric.compute -> clean -> percentile.
"""

from __future__ import annotations

from typing import Iterable

import pandas as pd

from core.config import PERCENTILE_MIN_HISTORY
from core.data.validation import RangeQualitySummary, flag_unreliable_range, summarize_range_flags
from core.metrics.helpers import finite_or_nan, prepare_inputs
from core.metrics.registry import get_metric
from core.percentiles import point_in_time_percentile


def compute_metric_frame(
    ohlc_df: pd.DataFrame,
    metric_id: str,
    window: int,
    *,
    min_history: int | None = None,
) -> pd.DataFrame:
    """Raw metric and its point-in-time percentile for every date, sorted by date.

    min_history overrides config.PERCENTILE_MIN_HISTORY for this call.
    """
    spec = get_metric(metric_id)
    df, window = prepare_inputs(ohlc_df, spec.required_columns, window, spec.min_window)

    raw = spec.compute(df, window)
    if not isinstance(raw, pd.Series) or len(raw) != len(df) or not raw.index.equals(df.index):
        raise RuntimeError(f"Metric {spec.id!r} must return a Series with one value per input row.")
    raw = finite_or_nan(raw)
    if spec.uses_ohlc_range:
        # Blank before ranking, so unreliable windows never enter the percentile history.
        flagged = flag_unreliable_range(df).astype("float64")
        raw = raw.mask(flagged.rolling(window, min_periods=1).max() > 0)

    history = PERCENTILE_MIN_HISTORY if min_history is None else min_history
    percentile = point_in_time_percentile(raw, spec.rank, history)

    return pd.DataFrame(
        {
            "date": df["date"],
            spec.raw_name(window): raw,
            spec.percentile_name(window): percentile,
        }
    )


def compute_metric_frames(
    ohlc_df: pd.DataFrame,
    metric_ids: Iterable[str],
    window: int,
    *,
    min_history: int | None = None,
) -> dict[str, pd.DataFrame]:
    """compute_metric_frame for several metrics: {metric_id: frame}."""
    return {
        metric_id: compute_metric_frame(ohlc_df, metric_id, window, min_history=min_history)
        for metric_id in metric_ids
    }


def range_quality_summary(ohlc_df: pd.DataFrame) -> RangeQualitySummary:
    """What was flagged as unreliable, for the UI notice (``.message()`` is None if nothing)."""
    return summarize_range_flags(ohlc_df)
