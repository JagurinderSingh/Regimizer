"""Streamlit calendar date-picker widgets whose range follows the selected ticker.

The pickers are locked until a valid ticker is chosen. Once it is, both pickers
are limited to that ticker's data coverage (registry ``startDate`` .. ``endDate``)
and pre-select the full coverage, so the user never has to look it up.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Mapping

import pandas as pd
import streamlit as st

# Used only when the registry has no (or unusable) coverage dates for a ticker.
FALLBACK_MIN_DATE = date(1970, 1, 1)

# Show the empty-state placeholder as YYYY/MM/DD instead of yyyy/mm/dd.
_UPPERCASE_PLACEHOLDER_CSS = """
<style>
[data-testid="stDateInput"] input,
[data-testid="stDateInput"] input::placeholder {
    text-transform: uppercase !important;
}
/* Collapse the wrapper that holds this <style> so it adds no gap above the pickers. */
[data-testid="stElementContainer"]:has(.dp-upper-css),
.element-container:has(.dp-upper-css) {
    display: none !important;
}
</style>
<span class="dp-upper-css"></span>
"""


@dataclass(frozen=True)
class DateBounds:
    """Selectable date window for one ticker."""

    ticker: str
    min_date: date
    max_date: date
    from_registry: bool = True  # False when fallback bounds were used


def _to_date(value: Any) -> date | None:
    """Parse a registry date cell (str / Timestamp / date / NaN) into a date, or None."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def compute_date_bounds(
    ticker: str,
    row: Mapping[str, Any] | pd.Series | None,
    today: date | None = None,
) -> DateBounds:
    """Return the selectable date window for `ticker` from its registry `row`.

    - min = registry startDate, max = registry endDate (never later than today).
    - A missing/corrupt date, or start > end, falls back to FALLBACK_MIN_DATE / today
      and sets ``from_registry=False``.
    """
    today = today or date.today()
    start = _to_date(row.get("startDate")) if row is not None else None
    end = _to_date(row.get("endDate")) if row is not None else None

    complete = start is not None and end is not None
    end = min(end, today) if end is not None else today
    start = start if start is not None else FALLBACK_MIN_DATE

    if start > end:  # corrupt / future-dated metadata -> don't lock the user out
        return DateBounds(ticker, FALLBACK_MIN_DATE, today, from_registry=False)
    return DateBounds(ticker, start, end, from_registry=complete)


def validate_date_range(
    bounds: DateBounds | None,
    start: date | None,
    end: date | None,
) -> tuple[str, str] | None:
    """Backend guard run before a request is sent. Returns ``(title, message)`` or None if OK.

    Rules: both dates present; both inside the ticker's data coverage; and the start
    date is the same day as, or earlier than, the end date.
    """
    if start is None or end is None:
        return "Invalid Date Range", "Please pick a start and end date."
    if bounds is not None and not (
        bounds.min_date <= start <= bounds.max_date
        and bounds.min_date <= end <= bounds.max_date
    ):
        return (
            "Date Out of Range",
            f"{bounds.ticker} has data from {bounds.min_date.isoformat()} "
            f"to {bounds.max_date.isoformat()}. Choose dates inside that range.",
        )
    if start > end:
        return "Invalid Date Range", "Start date must be the same as or earlier than the end date."
    return None


def _picker(label: str, key: str, bounds: DateBounds | None, default: str) -> date | None:
    """Render one date picker; locked and empty when there is no valid ticker."""
    st.markdown(_UPPERCASE_PLACEHOLDER_CSS, unsafe_allow_html=True)  # <-- added
    if bounds is None:
        st.date_input(label, value=None, disabled=True, key=f"{key}__locked")
        return None

    chosen_default = bounds.min_date if default == "min" else bounds.max_date
    # The ticker and range are part of the widget key, so switching ticker always
    # builds a fresh widget at the new default and can never hold an out-of-range date.
    widget_key = f"{key}__{bounds.ticker}__{bounds.min_date.isoformat()}__{bounds.max_date.isoformat()}"
    selected = st.date_input(
        label,
        value=chosen_default,
        min_value=bounds.min_date,
        max_value=bounds.max_date,
        key=widget_key,
    )
    if isinstance(selected, (tuple, list)):
        selected = selected[0] if selected else None
    return selected


def start_date_input(bounds: DateBounds | None, key: str = "start_date_input") -> date | None:
    """Start-date picker: earliest selectable day is the ticker's first data day (pre-selected)."""
    return _picker("Start Date", key, bounds, default="min")


def end_date_input(bounds: DateBounds | None, key: str = "end_date_input") -> date | None:
    """End-date picker: latest selectable day is the ticker's last data day (pre-selected)."""
    return _picker("End Date", key, bounds, default="max")
