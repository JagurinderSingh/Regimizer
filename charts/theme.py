"""Shared Plotly layout configurations matching DESIGN.md dark and light tokens."""

from copy import deepcopy
from typing import Any

PLOTLY_LAYOUT_DARK: dict[str, Any] = dict(
    paper_bgcolor="#0A0E1A",
    plot_bgcolor="#111827",
    font=dict(
        family="JetBrains Mono, monospace",
        size=11,
        color="#94A3B8",
    ),
    xaxis=dict(
        gridcolor="#1E293B",
        linecolor="#1E293B",
        zerolinecolor="#1E293B",
        tickfont=dict(size=10, color="#64748B"),
    ),
    yaxis=dict(
        gridcolor="#1E293B",
        linecolor="#1E293B",
        zerolinecolor="#1E293B",
        tickfont=dict(size=10, color="#64748B"),
    ),
    margin=dict(l=48, r=16, t=32, b=32),
    hoverlabel=dict(
        bgcolor="#1A1F2E",
        font_color="#F1F5F9",
        font_family="JetBrains Mono, monospace",
        font_size=12,
        bordercolor="#334155",
    ),
    hovermode="x unified",
)

PLOTLY_LAYOUT_LIGHT: dict[str, Any] = dict(
    paper_bgcolor="#F8FAFC",
    plot_bgcolor="#FFFFFF",
    font=dict(
        family="JetBrains Mono, monospace",
        size=11,
        color="#475569",
    ),
    xaxis=dict(
        gridcolor="#E2E8F0",
        linecolor="#E2E8F0",
        zerolinecolor="#E2E8F0",
        tickfont=dict(size=10, color="#94A3B8"),
    ),
    yaxis=dict(
        gridcolor="#E2E8F0",
        linecolor="#E2E8F0",
        zerolinecolor="#E2E8F0",
        tickfont=dict(size=10, color="#94A3B8"),
    ),
    margin=dict(l=48, r=16, t=32, b=32),
    hoverlabel=dict(
        bgcolor="#FFFFFF",
        font_color="#0F172A",
        font_family="JetBrains Mono, monospace",
        font_size=12,
        bordercolor="#CBD5E1",
    ),
    hovermode="x unified",
)


def get_plotly_layout(theme: str = "dark") -> dict[str, Any]:
    """Return a fresh copy of the Plotly layout dict for 'dark' or 'light' mode."""
    base = PLOTLY_LAYOUT_LIGHT if theme == "light" else PLOTLY_LAYOUT_DARK
    return deepcopy(base)
