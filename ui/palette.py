"""The three fixed metric colours and the rule that hands them out.

A metric has no colour of its own. The colours belong to three *slots*, and a slot is given to a
metric when the user switches it on:

  * the first metric switched on gets slot 1 (sky blue, the old "Rolling return" colour),
  * the second gets slot 2 (amber, the old "Volatility (close-to-close)" colour),
  * the third gets slot 3 (magenta, the old "Volume (annualized)" colour).

A metric keeps its slot for as long as it stays on, so switching another metric off never
recolours the ones that remain. The slot it frees is the next one handed out (lowest first).
Nothing here calls Streamlit: the rules are pure so they can be tested on their own.
"""

from __future__ import annotations

from typing import Iterable, Mapping, MutableMapping, Sequence

SLOT_COLORS: tuple[str, ...] = ("#0EA5E9", "#F59E0B", "#D946EF")  # blue, amber, magenta
COLORS_KEY = "metric_colors"  # session_state key: {metric_id: "#RRGGBB"}


def assign_colors(selected: Iterable[str], previous: Mapping[str, str] | None = None) -> dict[str, str]:
    """{metric_id: colour} for the selected metrics, in selection order.

    A metric that was already on keeps its colour. A newly switched-on metric takes the lowest free
    slot. Anything in `previous` that is no longer selected, not one of the fixed colours, or
    sharing a colour with another metric is ignored, so a stale or damaged `previous` can never
    produce a duplicate colour. More metrics than slots get no colour (the UI caps the selection
    at the number of slots, so this only matters for bad input).
    """
    ids = list(dict.fromkeys(selected))
    previous = previous if isinstance(previous, Mapping) else {}
    result: dict[str, str] = {}
    used: set[str] = set()
    for metric_id in ids:
        colour = previous.get(metric_id)
        if colour in SLOT_COLORS and colour not in used:
            result[metric_id] = colour
            used.add(colour)
    free = [c for c in SLOT_COLORS if c not in used]
    for metric_id in ids:
        if metric_id not in result and free:
            result[metric_id] = free.pop(0)
    return {m: result[m] for m in ids if m in result}


def sync_colors(session_state: MutableMapping, selected: Sequence[str]) -> dict[str, str]:
    """Bring the stored colours in line with the current selection and return them.

    Safe to call as often as needed (it is idempotent), so it can run at the top of every script
    run and again wherever the selection may just have changed.
    """
    colors = assign_colors(selected, session_state.get(COLORS_KEY))
    if session_state.get(COLORS_KEY) != colors:
        session_state[COLORS_KEY] = colors
    return colors
