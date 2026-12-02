"""Streamlit calendar date-picker widgets whose range follows the selected ticker.

The inputs are strictly sequential:

1. Ticker  - must be a valid registry symbol; until then both pickers are locked.
2. Start   - unlocks with a valid ticker; selectable days are the ticker's coverage
             (registry ``startDate`` .. ``endDate``), everything else is disabled.
3. End     - unlocks once a start date is chosen; selectable days run from the
             chosen start date up to the ticker's last data day.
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


def _picker_css() -> None:
    st.markdown(_UPPERCASE_PLACEHOLDER_CSS, unsafe_allow_html=True)


def _as_date(selected: Any) -> date | None:
    """Normalise whatever st.date_input returns into a single date (or None)."""
    if isinstance(selected, (tuple, list)):
        selected = selected[0] if selected else None
    return selected


def start_date_input(bounds: DateBounds | None, key: str = "start_date_input") -> date | None:
    """Step 2 of the flow: Start-date picker.

    - Locked (disabled, empty) until a valid ticker is chosen.
    - Once unlocked it starts EMPTY; the user must pick a day themselves.
    - Selectable days: the ticker's first data day .. its last data day. Everything
      outside that window is disabled in the calendar.
    """
    _picker_css()
    if bounds is None:
        st.date_input("Start Date", value=None, disabled=True, key=f"{key}__locked")
        return None

    # Ticker and range are part of the key: switching ticker builds a fresh, empty
    # widget, so a stale date from the previous ticker can never survive.
    widget_key = f"{key}__{bounds.ticker}__{bounds.min_date.isoformat()}__{bounds.max_date.isoformat()}"
    selected = st.date_input(
        "Start Date",
        value=None,
        min_value=bounds.min_date,
        max_value=bounds.max_date,
        key=widget_key,
    )
    return _as_date(selected)


def end_date_input(
    bounds: DateBounds | None,
    start: date | None = None,
    key: str = "end_date_input",
) -> date | None:
    """Step 3 of the flow: End-date picker.

    - Locked until a valid ticker AND a valid start date have been chosen.
    - Selectable days: the chosen start date .. the ticker's last data day.
    - Opens pre-selected on the last data day (a valid value); the user can change it
      to anything inside the window. If they later move the start date past a
      previously chosen end date, the end falls back to the last data day.
    """
    _picker_css()
    if bounds is None or start is None or not (bounds.min_date <= start <= bounds.max_date):
        st.date_input("End Date", value=None, disabled=True, key=f"{key}__locked")
        return None

    # The start date is part of the key because the picker's minimum depends on it.
    widget_key = (
        f"{key}__{bounds.ticker}__{start.isoformat()}__{bounds.max_date.isoformat()}"
    )
    memory_key = f"{key}__last_choice__{bounds.ticker}"
    remembered = st.session_state.get(memory_key)
    default = remembered if isinstance(remembered, date) and start <= remembered <= bounds.max_date else bounds.max_date

    selected = _as_date(
        st.date_input(
            "End Date",
            value=default,
            min_value=start,
            max_value=bounds.max_date,
            key=widget_key,
        )
    )
    if selected is not None:
        st.session_state[memory_key] = selected
    return selected
