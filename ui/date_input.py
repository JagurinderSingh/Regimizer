"""Streamlit calendar date-picker widgets for start and end dates."""

from datetime import date, timedelta

import streamlit as st


def start_date_input(key: str = "start_date_input") -> date:
    """Render a calendar date picker for the start date (defaults to 5 years ago)."""
    today = date.today()
    default_start = today - timedelta(days=365 * 5)
    selected = st.date_input(
        "Start Date",
        value=default_start,
        max_value=today,
        key=key,
    )
    if isinstance(selected, tuple):
        return selected[0]
    return selected


def end_date_input(key: str = "end_date_input") -> date:
    """Render a calendar date picker for the end date (defaults to today)."""
    today = date.today()
    selected = st.date_input(
        "End Date",
        value=today,
        max_value=today,
        key=key,
    )
    if isinstance(selected, tuple):
        return selected[0]
    return selected
