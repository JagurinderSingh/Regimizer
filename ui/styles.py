"""Injects the Aurora CSS (tokens + stylesheet) and the crosshair script for the active theme."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from ui.charts.brand_runtime import BRAND_RUNTIME_SOURCE
from ui.charts.crosshair_sync import CROSSHAIR_SYNC_JS
from ui.tokens import _FONT_IMPORT, THEME_TOKENS

_UI_DIR = Path(__file__).resolve().parent

# st.html executes only one <script> per call, so both singleton scripts share one tag.
SCRIPTS_HTML = "<script>" + CROSSHAIR_SYNC_JS + "\n;\n" + BRAND_RUNTIME_SOURCE + "</script>"


def read_css(name: str) -> str:
    return (_UI_DIR / name).read_text(encoding="utf-8")


def theme_tokens(theme: str) -> dict[str, str]:
    return THEME_TOKENS["light"] if theme == "light" else THEME_TOKENS["dark"]


def build_css(theme: str) -> str:
    """The full <style> block: font import, token variables, base CSS, then the layout CSS."""
    root_vars = "\n".join(f"--{k.replace('_', '-')}: {v};" for k, v in theme_tokens(theme).items())
    return (
        f"<style>\n{_FONT_IMPORT}\n:root {{\n{root_vars}\n}}\n"
        f"{read_css('styles.css')}\n{read_css('styles_layout.css')}\n</style>"
    )


def inject_theme_css(theme: str) -> None:
    """Inject Aurora CSS tokens and widget overrides for dark or light mode.

    The crosshair-sync and brand-runtime scripts (one <script> tag) ride along in this existing (zero-height) element so no extra
    element / layout gap is added. It is a singleton, so re-injection is harmless.
    """
    st.html(build_css(theme) + SCRIPTS_HTML, unsafe_allow_javascript=True)
