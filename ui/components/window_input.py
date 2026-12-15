"""Streamlit numeric input widget for rolling window length in days."""

from __future__ import annotations

import datetime as dt

import streamlit as st

from ui import state

FALLBACK_MAX = 100_000  # used only while the dates are not chosen yet
DEFAULT_WINDOW = 30


def window_length_input(
    start: dt.date | None = None,
    end: dt.date | None = None,
    key: str = "window_input",
) -> int:
    """Render a days-only numeric input for the rolling window duration.

    Any whole number from 1 up to the trading days in the chosen date range is allowed (estimated from
    the dates; the exact count is only known after the data is fetched). A metric that cannot use the
    window simply shows why in its own card.
    """
    maximum = state.estimate_trading_days(start, end) or FALLBACK_MAX
    current = st.session_state.get(key)
    if isinstance(current, (int, float)) and current > maximum:
        st.session_state[key] = maximum  # the range got shorter than the typed window
    value = st.number_input(
        "Rolling Window",
        min_value=1,
        max_value=maximum,
        value=min(DEFAULT_WINDOW, maximum),
        step=1,
        key=key,
        help="Rolling lookback window in trading days (up to the days in the chosen date range)",
    )
    return int(value)
