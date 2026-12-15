"""The metric contract: what every metric file must declare and how its compute function behaves.

Each metric file defines a ``compute(ohlc_df, window) -> pd.Series`` plus a module-level
``SPEC = MetricSpec(...)``. The registry discovers ``SPEC`` objects; nothing is registered by hand.

compute() rules:
  * ``ohlc_df`` is already validated: non-empty, has ``date`` plus the spec's required columns,
    sorted by date ascending, with a clean RangeIndex.
  * It returns a float Series with exactly the same index as ``ohlc_df`` (one raw value per row).
  * It uses only rows up to the current one (trailing windows only, never future rows).
  * Rows without enough history are NaN. It does not rank or percentile anything.

A window the metric cannot use (shorter than ``min_window``, or as long as the data) is never an
error: the pipeline returns a blank series together with the reason (see core/pipeline.py).

Three kinds of metric exist:
  * normal: every value is a function of the last ``window`` rows (``window_local=True``);
  * recursive: Wilder / EMA style, each value depends on the previous one (``window_local=False``);
    the first three windows are blank as warm-up;
  * fixed-parameter (``window_independent=True``): MACD 12/26/9 and friends. The window only has to
    be at least ``min_window``; above that the numbers do not change with it.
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
    "trend_momentum",
    "range_structure",
    "money_flow",
    "market_relative",
)
DIRECTIONS = ("good", "risk", "neutral")  # high value is: good / riskier / neither
VALUE_FORMATS = ("pct", "ratio", "number", "compact")  # pct = value is already in percent units

_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

# Benchmark columns are the benchmark's OHLCV columns with this prefix (bm_adjClose, ...).
BENCHMARK_PREFIX = "bm_"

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
    window_independent: bool = False  # True -> fixed parameters (MACD 12/26/9): window only needs >= min_window
    fixed_label: str | None = None  # shown next to a fixed-parameter metric, e.g. "fixed 12/26/9"
    needs_benchmark: bool = False  # True -> reads the benchmark's bm_* columns
    window_local: bool = True  # True -> each value depends only on the last `window` rows (can be chunked)
    lookback_windows: int = 1  # window_local only: how many windows of earlier rows one value needs
    range_mask_windows: int = 1  # blank this many windows after a flagged OHLC row (recursive range metrics: 3)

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
        for flag in ("window_independent", "needs_benchmark", "window_local"):
            if not isinstance(getattr(self, flag), bool):
                raise ValueError(f"Metric '{self.id}': {flag} must be a bool.")
        if self.fixed_label is not None and (not isinstance(self.fixed_label, str) or not self.fixed_label.strip()):
            raise ValueError(f"Metric '{self.id}': fixed_label must be a non-empty string or None.")
        if self.fixed_label is not None and not self.window_independent:
            raise ValueError(f"Metric '{self.id}': fixed_label only makes sense with window_independent=True.")
        for flag in ("lookback_windows", "range_mask_windows"):
            value = getattr(self, flag)
            if isinstance(value, bool) or not isinstance(value, numbers.Integral) or value < 1:
                raise ValueError(f"Metric '{self.id}': {flag} must be a positive integer.")
        bench_cols = [c for c in self.required_columns if c.startswith(BENCHMARK_PREFIX)]
        if self.needs_benchmark != bool(bench_cols):
            raise ValueError(
                f"Metric '{self.id}': needs_benchmark must be True exactly when required_columns "
                f"include {BENCHMARK_PREFIX!r} columns."
            )
        for field_name in ("raw_column", "percentile_column"):
            template = getattr(self, field_name)
            if not isinstance(template, str) or (not self.window_independent and "{window}" not in template):
                raise ValueError(f"Metric '{self.id}': {field_name} must be a template containing '{{window}}'.")
            try:
                rendered = template.format(id=self.id, window=1)
            except (KeyError, IndexError, ValueError) as exc:
                raise ValueError(f"Metric '{self.id}': bad {field_name} template {template!r}.") from exc
            if not rendered.isidentifier():
                raise ValueError(f"Metric '{self.id}': {field_name} must render a column name like 'abc_1d'.")
            if self.window_independent and template.format(id=self.id, window=1) != template.format(id=self.id, window=2):
                raise ValueError(f"Metric '{self.id}': a window_independent metric's {field_name} must not depend on the window.")
        if self.raw_name(1) == self.percentile_name(1):
            raise ValueError(f"Metric '{self.id}': raw and percentile column names must differ.")

    def raw_name(self, window: int) -> str:
        """Column name of the raw metric for this window (e.g. 'rolling_30d_return_pct')."""
        return self.raw_column.format(id=self.id, window=window)

    def percentile_name(self, window: int) -> str:
        """Column name of the percentile for this window."""
        return self.percentile_column.format(id=self.id, window=window)
