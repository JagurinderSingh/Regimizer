"""Number formatting for metric values, driven by each metric's ``value_format``.

Pure Python (no Streamlit). Blank / non-finite values always render as an em dash, never as 0.
"""

from __future__ import annotations

import math
from typing import Any

BLANK = "—"
_COMPACT_UNITS = ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K"))


def _finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _small(number: float) -> bool:
    """True when fixed decimals would hide the value (a non-zero reading below 0.005)."""
    return number != 0 and abs(number) < 0.005


def format_value(value: Any, value_format: str) -> str:
    """Display text for a raw metric value.

    pct     -> '21.05%'   (the value is already in percent units)
    ratio   -> '1.139'    (3 decimals)
    number  -> '1,234.57' (2 decimals, thousands separators)
    compact -> '2.33B'    (K / M / B / T)

    Tiny non-zero readings switch to 3 significant digits in scientific form, so they never
    show as 0.00.
    """
    number = _finite(value)
    if number is None:
        return BLANK
    if value_format == "compact":
        for size, suffix in _COMPACT_UNITS:
            if abs(number) >= size:
                return f"{number / size:.2f}{suffix}"
        return f"{number:,.0f}" if number == int(number) else f"{number:,.2f}"
    if _small(number):
        return f"{number:.3g}" + ("%" if value_format == "pct" else "")
    if value_format == "pct":
        return f"{number:.2f}%"
    if value_format == "ratio":
        return f"{number:.3f}"
    return f"{number:,.2f}"


def format_raw_value(value: Any, value_format: str) -> str:
    """Raw metric value as shown in the header pills: ``format_value`` without any percent sign.

    Only the percentile carries a ``%`` in the pills, so a ``pct`` metric reads '21.05', not '21.05%'.
    (Cards elsewhere keep using ``format_value``, which still adds the sign.)
    """
    return format_value(value, value_format).removesuffix("%")


def format_percentile(value: Any) -> str:
    """'74.2' style percentile (one decimal), or an em dash."""
    number = _finite(value)
    return BLANK if number is None else f"{number:.1f}"
