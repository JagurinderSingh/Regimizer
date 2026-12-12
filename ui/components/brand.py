"""Brand bar, and the open/close handle for the left metrics panel."""

from __future__ import annotations

import streamlit as st

from ui.components.kpi_cards import logo_glyph, svg_img
from ui.styles import theme_tokens

# Panel icon: a rounded frame with a left column (same 2px-stroke family as the other icons).
_PANEL_ICON = (
    '<rect x="3" y="4" width="18" height="16" rx="3"/><line x1="9" y1="4" x2="9" y2="20"/>'
)


def _panel_toggle(theme: str) -> str:
    color = theme_tokens(theme)["text_secondary"]
    icon = svg_img(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="18" height="18" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{_PANEL_ICON}</svg>',
        "rg-icon",
    )
    return (
        '<button type="button" class="rg-panel-toggle" aria-label="Open or close the metrics panel" '
        f'title="Open or close the metrics panel">{icon}</button>'
    )


def render_brand_bar(theme: str) -> None:
    """Top brand row. Hidden while the left panel is open (the panel carries the brand then)."""
    st.html(
        f"""
        <div class="rg-brand rg-brand-main">
            <div class="rg-brand-left">
                {_panel_toggle(theme)}
                <div class="rg-logo">{logo_glyph(22)}</div>
                <div class="rg-brand-name">Regimizer</div>
            </div>
            <div class="rg-brand-tag">Market regime &amp; percentile analytics</div>
        </div>
        """
    )


def render_sidebar_head(theme: str) -> None:
    """Brand and close handle at the top of the left panel."""
    st.html(
        f"""
        <div class="rg-brand rg-brand-side">
            <div class="rg-brand-left">
                <div class="rg-logo">{logo_glyph(22)}</div>
                <div class="rg-brand-name">Regimizer</div>
            </div>
            {_panel_toggle(theme)}
        </div>
        <div class="rg-panel-title">Metrics</div>
        """
    )
