"""Streamlit numeric input widget for rolling window length in days."""

import streamlit as st


def window_length_input(key: str = "window_input") -> int:
    """Render a days-only numeric input for the rolling window duration."""
    value = st.number_input(
        "Rolling Window",
        min_value=2,
        max_value=1000,
        value=30,
        step=1,
        key=key,
        help="Rolling lookback window in trading days",
    )
    return int(value)
