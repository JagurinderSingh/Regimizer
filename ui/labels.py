"""Text shown on the KPI cards and chart legends. Pure (no Streamlit), so it can be tested on its own."""

from __future__ import annotations

import pandas as pd

from core.metrics.base import MetricSpec
from core.pipeline import MetricResult


def _date(ts: pd.Timestamp) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


def display_name(spec: MetricSpec, benchmark: str | None) -> str:
    """Metric name for legends and hovers; a market-relative metric also says which benchmark it is against."""
    if spec.needs_benchmark and benchmark:
        return f"{spec.name} (vs {benchmark})"
    return spec.name


def kpi_label(spec: MetricSpec, benchmark: str | None) -> str:
    label = f"{spec.name} percentile"
    if spec.needs_benchmark and benchmark:
        label += f" · vs {benchmark}"
    elif spec.fixed_label:
        label += f" · {spec.fixed_label}"
    return label


def kpi_sub(
    result: MetricResult,
    raw_text: str,
    *,
    as_of: pd.Timestamp | None = None,
    last_date: pd.Timestamp | None = None,
) -> tuple[str, str | None]:
    """(line under the value, hover text) for a KPI card.

    A blank metric shows its reason. Otherwise: the raw value, then (only when something delayed it) the
    start date, then (only when a gap exists inside the line) the gap dates, then the as-of date.
    """
    if result.is_blank:
        return (result.reason or "No value for this window."), None
    parts = [f"Raw: {raw_text}"]
    reasons = []
    if result.delayed_start is not None:
        parts.append(f"starts {_date(result.delayed_start)}")
        reasons.append(result.delay_reason)
    if result.gap_start is not None and result.gap_end is not None:
        parts.append(f"gap {_date(result.gap_start)} to {_date(result.gap_end)}")
        reasons.append(result.gap_reason)
    if as_of is not None and last_date is not None and pd.Timestamp(as_of) < pd.Timestamp(last_date):
        parts.append(f"as of {_date(as_of)}")  # the metric is blank on the latest dates
    hover = " ".join(r for r in reasons if r) or None
    return " · ".join(parts), hover
