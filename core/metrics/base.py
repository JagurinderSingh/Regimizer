"""The metric contract: what every metric file must declare and how its compute function behaves.

Each metric file defines a ``compute(ohlc_df, window) -> pd.Series`` plus a module-level
``SPEC = MetricSpec(...)``. The registry discovers ``SPEC`` objects; nothing is registered by hand.

compute() rules:
  * ``ohlc_df`` is already validated: non-empty, has ``date`` plus the spec's required columns,
    sorted by date ascending, with a clean RangeIndex.
  * It returns a float Series with exactly the same index as ``ohlc_df`` (one raw value per row).
  * It uses only rows up to the current one (trailing windows only, never future rows).
  * Rows without enough history are NaN. It does not rank or percentile anything.
"""

from __future__ import annotations

import numbers
import re
from dataclasses import dataclass
from typing import Callable

import pandas as pd

from core.data.validation import RANGE_COLUMNS
from core.percentiles import EXPANDING, RankPolicy

GROUPS = (
    "return_distribution",
    "volatility",
    "tail_risk",
    "risk_adjusted",
    "serial_dependence",
    "volume_liquidity",
    "market_relative",
)
DIRECTIONS = ("good", "risk", "neutral")  # high value is: good / riskier / neither
VALUE_FORMATS = ("pct", "ratio", "number", "compact")  # pct = value is already in percent units

_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

DEFAULT_RAW_COLUMN = "{id}_{window}d"
DEFAULT_PERCENTILE_COLUMN = "{id}_{window}d_percentile"

ComputeFn = Callable[[pd.DataFrame, int], pd.Series]


@dataclass(frozen=True)
class MetricSpec:
    id: str
    name: str
    group: str
    description: str
    compute: ComputeFn
    min_window: int
    required_columns: tuple[str, ...]
    direction: str
    color: str
    value_format: str
    rank: RankPolicy = EXPANDING
    anchor: float | None = None  # reference value worth drawing (e.g. 0.5 for Hurst), if any
    aliases: tuple[str, ...] = ()
    heavy: bool = False  # True -> slow to compute, so the pipeline should cache it
    raw_column: str = DEFAULT_RAW_COLUMN
    percentile_column: str = DEFAULT_PERCENTILE_COLUMN
    uses_ohlc_range: bool = False  # True -> blank wherever the window holds a flagged OHLC row

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not _ID_RE.match(self.id):
            raise ValueError(f"Metric id {self.id!r} must be lowercase snake_case.")
        for field_name in ("name", "description"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Metric '{self.id}': {field_name} must be a non-empty string.")
        if self.group not in GROUPS:
            raise ValueError(f"Metric '{self.id}': group {self.group!r} not in {GROUPS}.")
        if not callable(self.compute):
            raise ValueError(f"Metric '{self.id}': compute must be callable.")
        if (
            isinstance(self.min_window, bool)
            or not isinstance(self.min_window, numbers.Integral)
            or self.min_window < 1
        ):
            raise ValueError(f"Metric '{self.id}': min_window must be a positive integer.")
        if (
            not isinstance(self.required_columns, tuple)
            or not self.required_columns
            or not all(isinstance(c, str) and c and c != "date" for c in self.required_columns)
        ):
            raise ValueError(
                f"Metric '{self.id}': required_columns must be a non-empty tuple of column names "
                "(without 'date', which is always required)."
            )
        if self.direction not in DIRECTIONS:
            raise ValueError(f"Metric '{self.id}': direction {self.direction!r} not in {DIRECTIONS}.")
        if not isinstance(self.color, str) or not _COLOR_RE.match(self.color):
            raise ValueError(f"Metric '{self.id}': color must look like '#RRGGBB'.")
        if self.value_format not in VALUE_FORMATS:
            raise ValueError(f"Metric '{self.id}': value_format {self.value_format!r} not in {VALUE_FORMATS}.")
        if not isinstance(self.rank, RankPolicy):
            raise ValueError(f"Metric '{self.id}': rank must be a RankPolicy.")
        if self.anchor is not None and (isinstance(self.anchor, bool) or not isinstance(self.anchor, numbers.Real)):
            raise ValueError(f"Metric '{self.id}': anchor must be a number or None.")
        if not isinstance(self.aliases, tuple) or not all(isinstance(a, str) and a for a in self.aliases):
            raise ValueError(f"Metric '{self.id}': aliases must be a tuple of non-empty strings.")
        if not isinstance(self.heavy, bool):
            raise ValueError(f"Metric '{self.id}': heavy must be a bool.")
        if not isinstance(self.uses_ohlc_range, bool):
            raise ValueError(f"Metric '{self.id}': uses_ohlc_range must be a bool.")
        if self.uses_ohlc_range and not set(RANGE_COLUMNS) <= set(self.required_columns):
            raise ValueError(f"Metric '{self.id}': uses_ohlc_range needs required_columns {RANGE_COLUMNS}.")
        for field_name in ("raw_column", "percentile_column"):
            template = getattr(self, field_name)
            if not isinstance(template, str) or "{window}" not in template:
                raise ValueError(f"Metric '{self.id}': {field_name} must be a template containing '{{window}}'.")
            try:
                rendered = template.format(id=self.id, window=1)
            except (KeyError, IndexError, ValueError) as exc:
                raise ValueError(f"Metric '{self.id}': bad {field_name} template {template!r}.") from exc
            if not rendered.isidentifier():
                raise ValueError(f"Metric '{self.id}': {field_name} must render a column name like 'abc_1d'.")
        if self.raw_name(1) == self.percentile_name(1):
            raise ValueError(f"Metric '{self.id}': raw and percentile column names must differ.")

    def raw_name(self, window: int) -> str:
        """Column name of the raw metric for this window (e.g. 'rolling_30d_return_pct')."""
        return self.raw_column.format(id=self.id, window=window)

    def percentile_name(self, window: int) -> str:
        """Column name of the percentile for this window."""
        return self.percentile_column.format(id=self.id, window=window)
