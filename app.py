"""Regimizer — Quantitative Market Regime & Percentile Analytics Dashboard (entry point)."""

from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Regimizer",
    page_icon=str(Path(__file__).resolve().parent / "ui" / "static" / "favicon-96x96.png"),
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui.monitor import run  # noqa: E402  (page config must be the first Streamlit call)

run()
