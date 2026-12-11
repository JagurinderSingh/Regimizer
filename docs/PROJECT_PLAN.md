# Regimizer: Project Plan and Contributor Handbook

**Read this whole file before touching the code.** It is the single source of truth for what we are building, how, in what order, and what "done" means.

- **Last updated:** 2026-12-10
- **Owner (product decisions):** the project owner. Anything marked **OWNER DECISION** is not yours to decide. Ask.
- **Companion files:** `docs/metrics_catalog.md` (the locked metric list and exact formulas), `docs/ui_reference/` (the reference images), `README.md` (how to run the app).

## Contents

1. [The product in one page](#1-the-product-in-one-page)
2. [Non-negotiable rules](#2-non-negotiable-rules)
3. [Reference images](#3-reference-images)
4. [Where the project stands today](#4-where-the-project-stands-today)
5. [Architecture](#5-architecture)
6. [How to add a metric (recipe)](#6-how-to-add-a-metric-recipe)
7. [The UI system and the style freeze](#7-the-ui-system-and-the-style-freeze)
8. [Target UI specification](#8-target-ui-specification)
9. [Testing standard (nothing is accepted without it)](#9-testing-standard-nothing-is-accepted-without-it)
10. [The roadmap, step by step](#10-the-roadmap-step-by-step)
11. [UI iteration loop and change requests](#11-ui-iteration-loop-and-change-requests)
12. [Working agreement: when to ask, what to send](#12-working-agreement-when-to-ask-what-to-send)
13. [Open decisions register](#13-open-decisions-register)
14. [Risk register](#14-risk-register)
15. [Glossary, conventions, data caveats](#15-glossary-conventions-data-caveats)
16. [Appendix: checklists and templates](#16-appendix-checklists-and-templates)

---

## 1. The product in one page

**Regimizer answers one question: "Is what this stock is doing right now unusual for this stock?"**

For one ticker and a user-chosen rolling window, it computes a metric (volatility, volume, return, and about 50 others) for every date, then converts each value into a **percentile**: where that reading ranks against the stock's *own past*. Every percentile lives on the same 0 to 100 scale, so unlike things (volatility, volume, drawdown, skewness) can be drawn on one chart and compared.

- **Not a signal generator.** A 91st percentile reading means "unusual", not "about to reverse". Never write UI copy that implies prediction or advice.
- **Point-in-time.** The percentile at date *t* uses only data up to and including *t*. This is the product's central promise. Users can trust that the history is what a trader would have seen at the time.
- **Metric rule.** Every metric is a fixed formula computed from the window's numbers. No fitted models and no assumed parameters (see rule R2).
- **The signature interaction:** a pinned price chart on top, one overlay chart of percentile lines beneath it, a crosshair that moves through both at once, and a readout of every visible metric at the hovered date.

Later products (not part of this plan): a multi-ticker screener and **Factorax**, a separate research product that reuses this project's metric engine.

---

## 2. Non-negotiable rules

These apply to everyone, every time. Breaking one is a defect even if the code "works".

| # | Rule | In practice |
|---|---|---|
| **R1** | **The UI style is frozen.** | Do not change any color, gradient, glow, shadow, font, font weight, border radius, icon style, chart line style, or the dark/light theme values. You may *wire* data into the existing UI and *arrange* existing components. Details in section 7. |
| **R2** | **No fitted models, no assumed numbers.** | A metric is allowed only if its formula has no number someone had to pick and no model estimated from data. No GARCH, no regressions, no optimizers, no risk-free rate, no 95/99% levels, no thresholds, no chosen lags or tail fractions, no second window. The user's window is the only parameter. |
| **R3** | **No look-ahead, anywhere.** | A value at date *t* may depend only on rows up to *t*. Windows are trailing, never centered. Percentiles rank against the past only. Every metric has a test that proves it. |
| **R4** | **One-way architecture.** | `core/` never imports Streamlit. `ui/` never contains a formula. Percentile ranking exists in exactly one place (`core/percentiles.py`). Metric files compute raw values only. |
| **R5** | **The test gate.** | Every new or changed file must pass the gate in section 9 before it is accepted. If a test fails, fix the code. Never weaken, skip, or delete a test to get a pass. |
| **R6** | **Ask, don't assume.** | If anything is unclear, missing, or a judgment call, stop and ask (section 12). Wrong guesses cost more than questions. |
| **R7** | **Data is never altered silently.** | Bad data is flagged and shown to the user, not quietly fixed or dropped. A blank is honest. A quietly adjusted number is not. |
| **R8** | **Locked metric list.** | The metric list in `docs/metrics_catalog.md` is locked. Adding, removing or redefining a metric needs an OWNER DECISION and a catalog update first. |
| **R9** | **Secrets stay secret.** | Never commit `.env`, API keys, `cache/`, or exported ZIPs. `.env.example` lists variable names only. |
| **R10** | **Both themes work.** | The app has a dark and a light theme. Every UI change is verified in both. |

---

## 3. Reference images

### 3.1 Target layout (what we are building toward)

![Target layout: overlay workspace](ui_reference/target_layout_overlay_workspace.png)

**What this image is the authority for:** the overall look and feel, the layout (collapsible left metrics panel, pinned price chart on top, one overlay chart with legend chips, crosshair tooltip), the card style, the toggle style, and the high-regime band.

**What in this image is a placeholder and must NOT be copied literally:**

- All numbers ($77.68, 74.2, 68.9 and so on) are fake.
- The metric names Sharpe, Sortino, Omega, Calmar, Momentum, Drawdown and Dollar Volume are illustrative. The real list is `docs/metrics_catalog.md`. For example, Omega is not in the locked list.
- The group names in the left panel (Returns, Risk, Risk-adjusted, Participation) are illustrative. The real groups are the seven in the catalog (see D6).

**Deliberate differences between this image and the plan** (the plan wins for behavior, the image wins for appearance):

| Image shows | Plan |
|---|---|
| Correlation matrix on the main screen | Secondary view, built later (Phase 5), not on the main screen |
| A separate pane for volatility under the overlay | One overlay chart. Extra panes arrive later with an "Add pane" button (Phase 5) |
| Sharpe, Sortino and Omega selected | Default selection is **Return, Volatility, Volume** (the three existing metrics) |
| A fixed, always-open left panel | The left panel must collapse and expand, and the page must resize (section 8.3) |
| No KPI cards, no snapshot gauge | See D4. Do not delete the existing cards without an OWNER DECISION |

### 3.2 Current app (the style source of truth)

![Current app, dark theme](ui_reference/current_app_dark.png)

This is how the running app looks today. **This is the authority for the visual style.** Any new component must look like it belongs here: same card surfaces, same typography, same glow, same chip and pill styling, same chart look. The image above shows placeholder identical percentile values (90.8%); the real product computes different values per metric.

Other layouts we explored and rejected are in `docs/ui_inspiration/`. They are for history only. Do not build from them.

---

## 4. Where the project stands today

Verified state as of the date at the top of this file.

### 4.1 Done

| Area | Status | Notes |
|---|---|---|
| Folder structure | Done | See section 5.1. Moved with history preserved. |
| `core/config.py` | Done | `TRADING_DAYS_PER_YEAR = 252`, `PERCENTILE_MIN_HISTORY = 1` |
| `core/percentiles.py` | Done, tested | The one point-in-time percentile engine (expanding or trailing, tie-averaged, minimum history). |
| `core/metrics/base.py` | Done, tested | The metric contract (`MetricSpec`). |
| `core/metrics/helpers.py`, `registry.py` | Done, tested | Input checks; automatic metric discovery from the group folders. |
| `core/pipeline.py` | Done, tested | `compute_metric_frame(ohlc_df, metric_id, window)` is the only entry point the UI uses. |
| `core/data/validation.py` | Done, tested | Flags unreliable high/low rows. Connected to the range-based volatility metrics through the pipeline (P1.1). Not yet shown in the UI. |
| 45 metrics | 3 live, 42 built | `rolling_return`, `close_to_close_vol`, `volume` still reproduce the reference ZIP bit for bit. All single-stock metrics are built; the 42 new ones are not in the UI yet. |
| `app.py` | Wired | Calls `compute_metric_frame` for the three metrics. Looks and behaves as before. |
| Metric catalog | **Locked** | `docs/metrics_catalog.md`: 53 metrics plus `rolling_return` = **54 metric files**. |
| Automated tests | 520 pass (2026-12-11) | Sandbox only (D1). All new groups and parity. The earlier 654-test suite was not available, so it was not rerun. |

### 4.2 Metric build inventory

Of 54 metric files, **45 exist. The remaining 9 (market-relative) are deferred.**

| Group (folder) | Total | Exist | To build |
|---|---:|---:|---:|
| `return_distribution` | 12 (incl. `rolling_return`) | 12 | 0 |
| `volatility` | 11 | 11 | 0 |
| `tail_risk` | 5 | 5 | 0 |
| `risk_adjusted` | 5 | 5 | 0 |
| `serial_dependence` | 4 | 4 | 0 |
| `volume_liquidity` | 8 | 8 | 0 |
| `market_relative` | 9 | 0 | 9 |
| **Total** | **54** | **45** | **9** |

### 4.3 What is not done

- The UI still shows the original three separate percentile charts. The overlay chart, metric picker, collapsible left panel, readout, and data-quality notice do not exist yet.
- The UI does not show the validation notice yet.
- There is no benchmark (SPY) support, so the market-relative group is blocked.
- Percentiles show from the very first reading (100, 50, 33.3, ...). See D2.

---

## 5. Architecture

### 5.1 Folder structure (target)

```
Regimizer/
├── app.py                         thin entry: page config, calls ui/
├── requirements.txt               runtime dependencies (pinned)
├── README.md
├── .env / .env.example / .gitignore
├── .streamlit/config.toml         Streamlit theme config (commit it; ignore only secrets.toml)
├── cache/                         gitignored: cached fetches and computed series
│
├── core/                          PURE PYTHON. Never imports streamlit.
│   ├── config.py                  constants (252, min history)
│   ├── percentiles.py             THE percentile engine
│   ├── pipeline.py                the only door the UI uses
│   ├── regime.py                  composite regime banner logic (later)
│   ├── kpi.py                     price growth / CAGR for the headline card
│   ├── cache.py                   (only if performance requires it)
│   ├── data/
│   │   ├── tiingo_client.py       API fetch
│   │   ├── tickers_registry.py    supported-ticker list
│   │   ├── loader.py              fetch + clean (placeholder)
│   │   └── validation.py          flags unreliable rows; never changes data
│   └── metrics/
│       ├── base.py                MetricSpec (the contract)
│       ├── helpers.py             input checks
│       ├── registry.py            auto-discovers every metric file
│       └── <group>/<metric>.py    one file per metric, 7 group folders
│
├── ui/                            STREAMLIT LIVES ONLY HERE
│   ├── state.py                   all st.session_state keys
│   ├── monitor.py                 the main screen
│   ├── styles.css                 CSS (moved from app.py, byte for byte)
│   ├── components/                inputs, metric picker, legend chips, KPI cards, readout...
│   └── charts/                    theme, price_chart, overlay_chart, crosshair_sync
│
├── exports/                       zip_export.py, csv_export.py
└── docs/                          this file, metrics_catalog.md, ui_reference/, ui_inspiration/
```

### 5.2 Layering and dependency direction

```
ui/  ───►  core/pipeline.py  ───►  core/metrics/<group>/<metric>.py   (raw values)
                 │            └──►  core/percentiles.py               (ranking)
                 └──────────────►  core/data/validation.py            (flags)
core/data/tiingo_client.py ──► raw OHLCV DataFrame ──► pipeline
```

- A **metric file** never ranks and never reads the UI.
- The **percentile engine** knows nothing about metrics.
- The **pipeline** joins them and produces one tidy table per metric.
- The **UI** only calls the pipeline and the registry. It contains no formulas and no ranking.

### 5.3 Data flow for one metric

1. The app fetches OHLCV for the ticker and date range (columns: `date, open, high, low, close, volume, adjOpen, adjHigh, adjLow, adjClose, adjVolume, divCash, splitFactor`).
2. `compute_metric_frame(ohlc_df, metric_id, window)`:
   1. Validates the frame and window (same error messages the UI already shows).
   2. Sorts by date.
   3. Calls the metric's `compute()` for the raw series.
   4. Turns any infinite values into blanks.
   5. Ranks the raw series with the percentile engine.
   6. Returns `date | <raw column> | <percentile column>`.
3. Column names come from each metric's `MetricSpec`. The three existing metrics keep their original names (for example `rolling_30d_return_percentile`) because the UI and the ZIP export rely on them.

### 5.4 The percentile engine (exact meaning)

- Percentile at row *t* = the average rank of the raw value at *t* among all valid raw values from the start up to and including *t*, divided by their count, times 100. Equal values share their average rank (the same rule as pandas `rank(method="average")`).
- The result lies in (0, 100]. The first valid reading is always 100.
- Blank and infinite raw values are never ranked and never added to the history.
- `min_history` hides percentiles until that many valid readings exist. It never changes a value that is shown.
- A trailing policy (`RankPolicy(lookback=N)`) exists in the engine but **no metric uses it**. Everything ranks against its full past (rule R2, because a lookback length is a chosen number).

### 5.5 The metric contract (`MetricSpec`)

Every metric file defines `compute(ohlc_df, window) -> pd.Series` and a module-level `SPEC = MetricSpec(...)`.

| Field | Meaning |
|---|---|
| `id` | Unique lowercase snake_case id, for example `parkinson_vol` |
| `name`, `description` | Display name and one-sentence plain description (shown in the picker) |
| `group` | One of the 7 groups. **Must equal the folder name.** |
| `compute` | The function described below |
| `min_window` | Smallest window the metric is defined for. The pipeline rejects smaller windows with a clear message. |
| `required_columns` | Data columns used, excluding `date` |
| `direction` | `good`, `risk` or `neutral` (is a high value favorable, riskier, or neither) |
| `color` | `#RRGGBB`, a fixed line color. Chosen per D3 and recorded in the palette lock. |
| `value_format` | `pct`, `ratio`, `number` or `compact` (how the raw value is displayed) |
| `rank` | Always the default expanding policy |
| `anchor` | A reference value worth drawing, or `None` |
| `aliases` | Search words for the picker |
| `heavy` | `True` only if the metric is slow enough to need caching |
| `raw_column`, `percentile_column` | Column name templates containing `{window}` |
| `uses_ohlc_range` | `True` for metrics reading open, high or low. They go blank where validation flags a row. Requires all four adjusted OHLC columns in `required_columns`. |
| *planned:* `needs_benchmark` | `True` for the market-relative group. Added in Phase 4. |

**`compute()` rules:**

1. Input is already validated, sorted by date, with a clean `RangeIndex`.
2. Return a float Series with **exactly the input's index** (one value per row).
3. Use only rows up to the current one. Trailing windows only.
4. Rows without enough history are blank (NaN). Never fill them with 0.
5. Do not rank, scale to percentiles, cache, or touch the UI.
6. Do not modify the input frame.

### 5.6 Data validation

`core/data/validation.py` marks rows where the daily range is unreliable: missing or non-positive price, high below low, open or close outside the high-low range, or high equal to low. In the AAPL sample, 27 days in 1984-85 have high equal to low (the source only had a close, copied into open, high and low).

- It **flags only**. It never edits or drops data.
- Metrics that read open, high or low blank any window containing a flagged row. Close-based metrics ignore the flags.
- The UI shows a notice (for example "27 days between 1984-11-26 and 1985-10-30 have unreliable open/high/low/close data (high equals low), so range-based metrics are blank there.") and shades the flagged dates on the charts.

---

## 6. How to add a metric (recipe)

Follow these steps in order for **every** metric. Do not batch several metrics into one untested change.

1. **Read its row in `docs/metrics_catalog.md`.** The definition there is binding: formula, minimum window, direction, columns used. If the definition is ambiguous, ask (R6). Do not improvise.
2. **Check rule R2.** Is there any number in the formula that was picked rather than derived? If so, stop and ask.
3. **Create the file** `core/metrics/<group>/<id>.py` (the folder and a placeholder usually already exist).
4. **Write `compute()`** following the rules in 5.5.
5. **Write `SPEC`.** Pick `color` per D3, `value_format` from the table, `direction` from the catalog, and `min_window` from the catalog.
6. **If it reads open, high or low,** set `uses_ohlc_range=True` (and list all four adjusted OHLC columns).
7. **Write the tests** (section 9, Gate A) before calling it done.
8. **Run the gate** and attach the evidence to the hand-off (Appendix B).
9. **Check it in the app:** it must appear in the picker under its group, draw with its color, and show the right number format in the readout. No UI code should need to change for a new metric. If it does, the UI has a bug.

**Pattern to copy** (this is the real, tested `close_to_close.py`):

```python
"""Close-to-close annualized rolling volatility (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Sample std-dev of daily adjClose returns over `window` returns, annualized, in percent."""
    price = ohlc_df["adjClose"]
    daily_returns = price / price.shift(1) - 1
    return daily_returns.rolling(window=window).std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100


SPEC = MetricSpec(
    id="close_to_close_vol",
    name="Volatility (close-to-close)",
    group="volatility",
    description="Annualized standard deviation of daily adjusted-close returns over the rolling window, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#F59E0B",
    value_format="pct",
    aliases=("volatility", "vol", "realized volatility", "historical volatility", "hv"),
    raw_column="rolling_{window}d_volatility_pct",
    percentile_column="rolling_{window}d_volatility_percentile",
)
```

**Common mistakes (all have happened or nearly happened):**

- Using a centered rolling window (`center=True`). This peeks at the future.
- Filling blanks with 0. A blank means "not defined".
- Forgetting that `n` returns need `n + 1` prices.
- Returning a series with a different index (for example after `dropna()`).
- Hard-coding `252` in a file instead of importing `TRADING_DAYS_PER_YEAR`.
- Putting a percentile or rank inside a metric file.
- Leaving a placeholder `SPEC` missing. Files without a `SPEC` are silently treated as placeholders.

---

## 7. The UI system and the style freeze

### 7.1 What the UI is built on

- **Aurora design system.** Colors are design tokens in `THEME_TOKENS` (dark and light sets), exposed as CSS custom properties (`bg_base` becomes `--bg-base`). All styling resolves to those tokens. Today the tokens and roughly 700 lines of CSS live inside `app.py`. Step P2.0 moves them out **without changing a single character**.
- **Dark and light themes** switch with a toggle in the header.
- **Custom JavaScript** (`CROSSHAIR_SYNC_HTML`) is injected with the CSS and keeps the crosshair aligned across the Plotly charts.
- **Charts** are Plotly figures built in `ui/charts/` with shared styling from `ui/charts/theme.py`.
- Existing line colors for the live metrics (from `percentile_charts.py`): return `#0EA5E9`, volatility `#F59E0B`, volume `#D946EF`.
- The current app sets `initial_sidebar_state="collapsed"` and does not yet use the sidebar.

### 7.2 The freeze, precisely

**Allowed:**

- Wiring real data into existing components.
- Arranging existing components: where they sit, their order, grid proportions, widths and heights of containers.
- Adding a component **built only from existing tokens, classes and patterns** (for example the metric picker uses the existing toggle, card and chip styles).
- Changing text labels, as long as the tone matches the existing copy.
- Making layouts fluid so they follow the sidebar and window size.

**Forbidden without an explicit written OWNER DECISION:**

- Any color value, in any theme. This includes adding new colors.
- Gradients, glows, shadows, blur, borders and their radii.
- Fonts, sizes, weights, letter spacing, number formatting style.
- Icon style (use the same icon family the app already uses).
- Chart styling: line widths, fills, grid style, hover design, last-point marker, axis look.
- Animations and transitions.
- The dark and light token values.

**If something you need does not exist in the system** (for example a color for a new metric group, or a style for a disabled toggle), **stop and ask.** Do not invent it.

### 7.3 How the freeze is enforced

- **Palette lock (step P0.4).** The token values and metric line colors are exported to `docs/palette_lock.json`. A test scans `app.py`, `ui/` and the CSS for hex colors and fails on any color not in the lock. Changing the lock file requires an OWNER DECISION recorded in the change log.
- **Pure-move check (step P2.0).** When CSS moves out of `app.py`, a test compares the old and new CSS text. They must be identical.
- **Screenshot comparison (Gate B).** Every UI change is compared to the baseline screenshots in both themes. Only the intended differences may appear.

---

## 8. Target UI specification

### 8.1 Screen regions

```
┌───────────────────────────────────────────────────────────────────────────────┐
│ Header row: logo | Ticker | Start | End | Window | Compute | theme toggle      │
├──────────────┬────────────────────────────────────────────────────────────────┤
│ LEFT PANEL   │ Page title (ticker, window badge, date span) + data-quality note │
│ (collapsible)├────────────────────────────────────────────────────────────────┤
│              │ KPI cards / regime card (subject to D4)                          │
│ Metrics      ├────────────────────────────────────────────────────────────────┤
│ [search]     │ Pinned price chart (with price + growth chips)                   │
│ ▸ Group      ├────────────────────────────────────────────────────────────────┤
│   toggles    │ Overlay chart: legend chips (name, current percentile, toggle)   │
│ ▸ Group      │ 0-100 axis, lines only, optional "High regime" band, crosshair   │
│   toggles    ├────────────────────────────────────────────────────────────────┤
│ [Save view]  │ Readout at crosshair (price + every visible metric, raw + pct)   │
└──────────────┴────────────────────────────────────────────────────────────────┘
```

Exact proportions, spacing and component styling come from the two reference images and the existing app. When the images and the live app differ in appearance, **the live app wins** (section 3.2).

### 8.2 Overlay chart

- One Plotly figure. Y axis fixed 0 to 100 with ticks at 0, 25, 50, 75, 100 (as the current percentile charts).
- One line per visible metric, in that metric's fixed color. Lines only when two or more metrics are visible. What to do with a single metric (keep the current area fill or not) is D7.
- The warm-up period (before the first valid reading, or before `min_history`) is blank but stays on the timeline, as it does today.
- Dates flagged by validation are shaded and explained by the notice.
- Optional band for the high regime (80 to 100). Shown with the same styling as the reference image. A toggle controls it.
- Hovering a legend chip highlights that line and dims the others. Clicking a chip hides or shows the line. A soft cap of 6 visible metrics, with a gentle message beyond that.
- Default selection on first load: **Return, Volatility, Volume.**
- Fixed color per metric across sessions and themes (policy D3).

### 8.3 Collapsible left panel (new requirement)

The left metrics panel must **close and open**, and the whole page must **expand and contract with it**.

| Requirement | Detail |
|---|---|
| Control | A clear toggle to close and open the panel. Keyboard accessible. Tooltip. |
| Collapsed look | Either fully hidden or a slim icon rail (D5). |
| Page response | When the panel closes, the main area widens to use the space. When it opens, the main area narrows. This includes the header row, KPI cards, price chart, overlay chart and readout. |
| Charts | Charts redraw to the new width after the toggle. No stale-width charts, no horizontal scrolling, no overlapping elements. |
| Crosshair | Keeps working across both charts after any number of toggles. |
| State | Remembered during the session. The initial state at load is D5. |
| Themes | Works in dark and light. |
| Widths | Verified at 1280, 1440 and 1920 px wide (and any other width from D9). |

**Technical note.** Streamlit's built-in sidebar already collapses and resizes the main area, and it can be styled with the Aurora tokens. The known risk is that Plotly charts may not redraw after the toggle because no window resize event fires. Step P2.1 is a short spike to prove or fix this before the rest of the UI is built on it (risk K1).

### 8.4 Metric picker (left panel contents)

- Search box (matches name, id and aliases).
- Seven collapsible groups in catalog order, each with its metrics as toggles. Each toggle shows the metric's color dot and name. A short description appears on hover.
- Metrics that need a benchmark show as disabled with an explanation until the benchmark feature exists (Phase 4).
- Metrics flagged as "coarse" in the catalog (many ties or blanks, such as `jump_share`) show a small note.
- A "Save view" button (behavior arrives in Phase 5; present but inactive earlier only if the Owner wants it visible).
- The picker reads the registry. **Adding a metric must never require editing the picker.**

### 8.5 Readout and notices

- **Readout:** for the hovered date (or the latest date when nothing is hovered), show the price and, for each visible metric, the percentile and the raw value formatted per `value_format` (for example `90.8  ·  21.05%`).
- **Data-quality notice:** shown only when something is flagged, using the sentence generated by `validation.py`.
- **Method note:** a small info icon with the text "Percentiles use only data available at each date."

---

## 9. Testing standard (nothing is accepted without it)

### 9.1 Principles

1. **A file is accepted only after it passes every relevant check below.** "It runs" is not a pass.
2. **Tests are written with the code**, never promised for later.
3. **A failing test means the code is wrong.** Do not edit a test to make it pass unless the test itself is provably mistaken. In that case, write the reason in the hand-off and get the reviewer's agreement.
4. **Every bug fix starts with a test that fails first** and then passes.
5. **The whole suite runs before every hand-off**, not only the new tests. A new file must not break an old one.
6. **Tests prove behavior, not implementation.** They compare against hand calculations and independent references.

### 9.2 Gate A: backend file (a metric, helper, engine, validation, pipeline change)

| # | Check | How |
|---|---|---|
| A1 | Static check | `python -m pyflakes core ui` reports nothing. |
| A2 | Hand-calculated values | A tiny dataset whose answer you can compute on paper. Assert exact values. |
| A3 | Independent reference | Compare against a second implementation or a trusted library (scipy for skewness, kurtosis, MAD, IQR; plain loops for the rest). |
| A4 | **No look-ahead** | Cut the history at 25 or more random dates and confirm every value at or before the cut is unchanged. Also rewrite all future rows with random data and confirm the past does not change. |
| A5 | Edge cases | Smallest allowed window; window one below the minimum is rejected; window equal to the row count; constant (flat) prices; zero volume; missing values; infinite values; duplicate dates; unsorted input; very short history; blanks stay blank, never 0. |
| A6 | Flagged rows | For metrics using open, high or low: blank exactly where a flagged row sits inside the window, and nowhere else. |
| A7 | Contract | The registry loads the metric; `id`, `group` (equals folder), column names and `value_format` are valid; `compute` returns the input's index and does not modify the input. |
| A8 | Parity when refactoring | If behavior must not change, the new output equals the saved output **bit for bit** (the reference ZIP for the three original metrics). |
| A9 | **Mutation check** | Deliberately inject at least three bugs into the new code (off-by-one window, wrong constant, forgotten scaling, look-ahead). Every one must make a test fail. If one survives, the tests are too weak: add tests. |
| A10 | Full regression | The entire suite passes. |

### 9.3 Gate B: UI file

| # | Check | How |
|---|---|---|
| B1 | Static check | pyflakes clean. |
| B2 | **Palette guard** | The palette-lock test passes: no hex color outside `docs/palette_lock.json`. |
| B3 | Pure moves | When code or CSS is moved, a test shows the moved content is identical. |
| B4 | App smoke test | The app runs without error (Streamlit's `AppTest`) for AAPL at window 30, with default metrics, with every group's metrics toggled on in turn, in both themes. |
| B5 | Visual check | Screenshots in **dark and light** at 1280, 1440 and 1920 px wide. Compare to the baseline and the reference images. Only intended differences may appear. |
| B6 | Interaction check | Crosshair moves through price and overlay together; legend chips highlight and hide; the picker toggles metrics instantly; the left panel closes and opens ten times in a row with correct resizing every time; no errors in the browser console. |
| B7 | Style freeze check | Walk the list in 7.2 and confirm nothing forbidden changed. |
| B8 | Performance | Toggling a metric must not refetch data. Page response within the budget in D12. |
| B9 | Full regression | The entire suite passes. |

Automated tests cannot judge visual fidelity or the crosshair script. B5 and B6 are done by a person using the checklist in Appendix A and require Owner approval at the checkpoints in section 10.

### 9.4 Gate C: hand-off

Every hand-off includes the report in Appendix B: files changed, test counts, mutation results, screenshots (for UI), known limitations, and open questions. A hand-off without it is not accepted.

### 9.5 Commands

```bash
python -m pytest tests -q          # full suite, run in the contributor's sandbox (D1)
python -m pyflakes core ui         # static check
streamlit run app.py               # run the app from the project root
```

Always run from the project root so `core` and `ui` import as top-level packages.

---

## 10. The roadmap, step by step

**Order of work, at a glance:**

| Phase | Goal | Outcome |
|---|---|---|
| 0 | Align and lock the baseline | Decisions made, palette locked, baseline screenshots saved |
| 1 | **Volatility metrics (backend)** | 10 new metrics, all passing Gate A |
| 2 | **Wire volatility into the UI, then iterate until it feels right** | New UI v1: collapsible panel, picker, overlay, crosshair, readout, notices. Owner signs off. |
| 3 | Remaining metric groups, one at a time | Each group: build, wire, check, iterate. 32 more metrics. |
| 4 | Benchmark and market-relative group | SPY support and 9 more metrics |
| 5 | Product features | Saved views, extra panes, correlation, heatmap, scorecard, composite regime |
| 6 | Hardening and release | Performance, error handling, deployment, licensing |

**Order change (Owner, 2026-12-10):** the remaining backend groups are built before Phase 2. UI checks and Owner review of each group in the app happen once the UI exists.

**How each step is written:** *Goal*, *Tasks*, *Done when* (the acceptance criteria), and a **CHECKPOINT** wherever the Owner must look and approve before the work continues.

### Phase 0: Align and lock the baseline

**P0.1 Foundation running in the real project.** DONE (confirmed by the Owner).

**P0.2 Resolve the blocking decisions.** DONE 2026-12-10 (D4 to be reconfirmed against the target image).
- *Tasks:* the Owner answers D1 to D7 (section 13). The rest can wait until they block a step.
- *Done when:* each answer is recorded in section 13 with a date.
- **CHECKPOINT: Owner.**

**P0.3 Share the UI source files.** The UI work cannot start without reading the existing system. See the file list in section 12.3.
- *Done when:* the files are in the working copy and have been read.

**P0.4 Lock the palette.**
- *Tasks:* extract `THEME_TOKENS` (dark and light), the metric line colors and any other color constants into `docs/palette_lock.json`. Write the palette-guard test (B2).
- *Done when:* the guard passes on today's code and fails when a new hex color is deliberately added (mutation check). The Owner confirms the lock file.
- **CHECKPOINT: Owner.**

**P0.5 Save baseline screenshots.**
- *Tasks:* capture the current app for AAPL, window 30, default dates, **dark and light**, at 1280, 1440 and 1920 px wide, full page. Save to `docs/ui_reference/baseline_<theme>_<width>.png`.
- *Done when:* six images exist and show identical content except for theme and width.

**P0.6 Test tooling in the repo.** DROPPED (D1). Tests run in the contributor's sandbox and are not delivered. The sandbox does not persist, so a new session must rebuild them before relying on the gate.

### Phase 1: Volatility metrics (backend)

**The main motive of this phase:** all 10 remaining volatility metrics exist, are correct, and are safe.

**P1.1 Range-validity support in the pipeline.** DONE 2026-12-10 (`range_quality_summary()` is the UI helper).
- *Goal:* metrics that read open, high or low go blank wherever validation flags a row in their window.
- *Tasks:*
  1. Add `uses_ohlc_range: bool = False` to `MetricSpec` (with validation and tests).
  2. In `pipeline.compute_metric_frame`, when the spec has `uses_ohlc_range=True`, call `validation.flag_unreliable_range` on the prepared frame and blank every raw value whose window of `W` rows contains a flagged row. The percentile is computed **after** blanking, so flagged windows never enter the ranking history.
  3. Expose the validation summary to callers (a pipeline helper), so the UI can show the notice.
- *Done when:* Gate A passes, and the three existing metrics still reproduce the reference ZIP bit for bit (A8).
- **Note:** the same window rule applies to every OHLC-based metric by default. A metric may use a narrower rule only if its file explains why.

**P1.2 Build the ten metrics.** BUILT 2026-12-10, all in one delivery at the Owner's request. Close-based first (the flags do not apply), then range-based.

- File names follow the existing placeholders: `parkinson.py`, `garman_klass.py`, `rogers_satchell.py`.
- `bipower_variation` and `jump_share` use the W-1 adjacent pairs inside the window (to be confirmed by the Owner).
- Proposed line colors (amber/orange family, to be approved): downside `#EA580C`, upside `#FDBA74`, bipower `#FB923C`, jump share `#C2410C`, vol-of-vol `#D97706`, Parkinson `#FBBF24`, Garman-Klass `#B45309`, Rogers-Satchell `#CA8A04`, overnight `#EAB308`, intraday `#F97316`.
- Unused placeholders not in the catalog: `ewma.py`, `garch.py`, `yang_zhang.py`, `short_long_vol_ratio.py`.

| Order | id | Reads | Flags apply |
|---|---|---|---|
| 1 | `downside_deviation` | adjClose | No |
| 2 | `upside_deviation` | adjClose | No |
| 3 | `bipower_variation` | adjClose | No |
| 4 | `jump_share` | adjClose | No (coarse: many exact zeros) |
| 5 | `vol_of_vol` | adjClose | No (needs about 2 windows of history) |
| 6 | `parkinson_vol` | adjHigh, adjLow | Yes |
| 7 | `garman_klass_vol` | adjOpen, adjHigh, adjLow, adjClose | Yes |
| 8 | `rogers_satchell_vol` | adjOpen, adjHigh, adjLow, adjClose | Yes |
| 9 | `overnight_gap_vol` | adjOpen, adjClose | Yes (a flat row has open = close, which distorts the gap) |
| 10 | `open_to_close_vol` | adjOpen, adjClose | Yes (same reason) |

- *Tasks per metric:* follow the recipe in section 6, including color (D3) and Gate A in full.
- *Done when:* each metric passes Gate A individually, in order. Do not start the next metric until the previous one is accepted.

**P1.3 Group acceptance.** AWAITING OWNER REVIEW.
- *Tasks:*
  1. Run the entire suite and pyflakes.
  2. Produce the **sanity table** for AAPL at window 30 and 252: for every volatility metric, the latest raw value, latest percentile, first date with a value, and the count of blanks caused by validation.
  3. Check cross-metric sense: range-based volatilities should be in the same neighborhood as close-to-close volatility on recent data, and intraday plus overnight volatility should be smaller than close-to-close in most windows.
  4. Write the hand-off report.
- *Done when:* all gates pass and the Owner has looked at the sanity table.
- **CHECKPOINT: Owner reviews the sanity table.**

**Sanity table, AAPL, data to 2026-12-04** (latest raw / latest percentile / rows blanked by validation)

| Metric | W=30 | W=252 |
|---|---|---|
| `bipower_variation` | 25.25 / 25.8 / 0 | 23.56 / 13.1 / 0 |
| `downside_deviation` | 13.83 / 18.8 / 0 | 17.04 / 16.5 / 0 |
| `garman_klass_vol` | 22.51 / 30.1 / 251 | 21.86 / 22.3 / 486 |
| `open_to_close_vol` | 20.35 / 26.7 / 251 | 21.38 / 21.8 / 486 |
| `jump_share` | 0.00 / 19.5 / 0 | 10.58 / 67.3 / 0 |
| `overnight_gap_vol` | 18.16 / 54.9 / 251 | 15.06 / 15.9 / 486 |
| `parkinson_vol` | 21.88 / 28.9 / 251 | 21.72 / 21.9 / 486 |
| `rogers_satchell_vol` | 23.06 / 31.2 / 251 | 22.01 / 22.5 / 486 |
| `upside_deviation` | 20.08 / 28.9 / 0 | 18.18 / 12.3 / 0 |
| `vol_of_vol` | 0.17 / 78.8 / 0 | 0.14 / 84.7 / 0 |
| `close_to_close_vol` | 24.79 / 21.8 / 0 | 24.92 / 14.2 / 0 |

Over the last 1260 days, intraday volatility is below close-to-close on 94% (W=30) and 100% (W=252) of days; overnight on 97% and 100%.

### Phase 2: Wire volatility into the UI, then iterate until it feels right

**The main motive of this phase:** the volatility metrics appear in the real UI, in the existing style, and the Owner is happy with how it looks and feels. The UI skeleton built here serves every later metric.

**P2.0 Pure refactor: take CSS and tokens out of `app.py`.**
- *Tasks:* move `THEME_TOKENS`, the CSS and the injection helper into `ui/` (tokens module plus `ui/styles.css`), keeping the text **identical**. Move the page sections of `app.py` into `ui/monitor.py` and components, keeping behavior identical. `app.py` becomes a thin entry.
- *Done when:* B3 passes (old and new CSS text identical, token dictionaries equal); screenshots of all six baseline combinations show **zero** differences; Gate A and Gate B pass.
- **CHECKPOINT: Owner compares baseline screenshots before and after.**

**P2.1 Spike: collapsible panel and chart resizing.**
- *Goal:* prove that closing and opening the left panel makes the page and every chart resize correctly, before building on it (K1).
- *Tasks:* enable the Streamlit sidebar with a placeholder; toggle it repeatedly; observe the header row, cards and the existing Plotly charts. If charts do not redraw, add a resize handler to the already-injected script (a `ResizeObserver` that asks Plotly to resize) and re-test.
- *Done when:* ten consecutive toggles in dark and light at 1280, 1440 and 1920 px leave all charts correctly sized, with the crosshair still working. Findings are written up, including the chosen approach.

**P2.2 The left panel and the metric picker.**
- *Tasks:* build the panel per 8.3 and 8.4, reading the registry. Store the selection and open/closed state in `ui/state.py`. Default selection: Return, Volatility, Volume. Unavailable metrics are visibly disabled.
- *Done when:* Gate B passes; the picker lists the 13 existing metrics in their groups; toggling a metric does not refetch data and does not require pressing Compute.

**P2.3 The overlay chart.**
- *Tasks:* build `ui/charts/overlay_chart.py` per 8.2, reusing `ui/charts/theme.py` for all styling. It takes the frames for the visible metrics and their specs. Add the legend chips with current percentile and a toggle.
- *Done when:* Gate B passes; with the default three metrics, the lines equal the old three charts' data exactly (a test compares the plotted values with the pipeline output); with six metrics selected nothing overlaps or breaks.

**P2.4 Price chart and crosshair sync.**
- *Tasks:* place the pinned price chart above the overlay chart and wire the existing crosshair script to both.
- *Done when:* B6 passes for the crosshair across both charts, after panel toggles and after metric toggles.

**P2.5 Readout.**
- *Tasks:* build the readout of 8.5 with raw values formatted per `value_format`.
- *Done when:* each value shown matches the pipeline output for that date (tested), and the latest values show when nothing is hovered.

**P2.6 Data-quality notice and flagged-date shading.**
- *Tasks:* show the validation notice and shade flagged dates on both charts, in styling that already exists in the system (ask if none fits).
- *Done when:* AAPL with a start date before 1985 shows the notice with the 27-day sentence; a start date after 1985 shows nothing; range-based metrics are blank exactly on the flagged windows.

**P2.7 KPI cards and the regime snapshot (per D4).**
- *Tasks:* implement the Owner's decision on the existing KPI cards and the concentric percentile snapshot.
- *Done when:* the result matches the decision and passes Gate B in both themes.

**P2.8 Exports.**
- *Tasks:* keep the existing ZIP contents and file names for the three original metrics unchanged; add the selected new metrics per D10. Read `exports/zip_export.py` first.
- *Done when:* the ZIP for AAPL at window 252 contains the same three percentile files as before, bit for bit, plus whatever D10 decides.

**P2.9 Theme parity pass.**
- *Done when:* every screen and state from P2.2 to P2.8 was checked in dark and light, with screenshots.

**P2.10 Owner review session and iteration loop.**
- *Tasks:* the Owner uses the real app and lists every change they want. Run the loop in section 11 until the Owner signs off.
- *Done when:* the Owner records "UI v1 accepted" in the change log.
- **CHECKPOINT: Owner. This is the most important checkpoint in the project.**

### Phase 3: The remaining metric groups, one at a time

For **each** group below, run this identical loop. Do not start a group until the previous group is accepted.

1. **Build** the group's metrics with the recipe and Gate A (one metric at a time).
2. **Appear in the UI automatically.** The picker must show them with no UI code change. If it doesn't, fix the UI, not the metric.
3. **Look-and-format check:** colors, number formats, group label, tooltips, the "coarse" note where the catalog says so.
4. **Sanity table** for AAPL (window 30 and 252) and a second ticker with a different character (a recent IPO and a low-priced stock are good tests).
5. **CHECKPOINT: Owner** reviews the group in the real UI. Any UI change requests go through section 11.

| Order | Group | New metrics | Group-specific points to watch |
|---|---|---:|---|
| 3.1 | `return_distribution` | 11 | Skewness needs window 3 or more, kurtosis 4 or more; compare with scipy; blanks when variance is 0. |
| 3.2 | `tail_risk` | 5 | Drawdown values are **positive depths**; define the in-window peak exactly as in the catalog; duration is in rows. |
| 3.3 | `risk_adjusted` | 5 | No risk-free rate; blank (not 0, not infinity) when the denominator is 0. |
| 3.4 | `serial_dependence` | 4 | Small windows give unreliable statistics, so the minimum windows in the catalog matter. Runs test needs both up and down days. |
| 3.5 | `volume_liquidity` | 7 | Uses raw `close` and `volume` for dollar volume and Amihud; Roll is blank when its covariance is not negative. |

Total after Phase 3: **45 single-stock metrics, including `rolling_return`** (everything except the 9 market-relative metrics).

#### 3.1 `return_distribution`: BUILT 2026-12-10, awaiting Owner review

- Raw values use the trailing window; percentiles are expanding.
- Flat windows (all returns equal) are blank for z-score, skewness and kurtosis.
- At very small windows (z-score at 2, skewness at 3) values barely vary, so their percentiles mean little.
- Proposed line colors (blue/cyan family) are in each file's `SPEC`, to be approved.
- Unused placeholders not in the catalog: `jarque_bera.py`, `mean_log_return.py`, `tail_ratio.py`.
- Still to do from the group loop: sanity table on a second ticker, UI check.

**Sanity table, AAPL, data to 2026-12-04** (latest raw / latest percentile)

| Metric | W=30 | W=252 |
|---|---|---|
| `coefficient_of_variation` | 185.769 / 97.8 | 17.114 / 50.7 |
| `excess_kurtosis` | 3.272 / 86.6 | 3.183 / 60.3 |
| `gain_loss_ratio` | 1.702 / 90.0 | 1.139 / 68.4 |
| `hit_rate` | 36.667 / 8.3 | 50.794 / 53.9 |
| `interquartile_range` | 1.799 / 25.5 | 1.729 / 16.6 |
| `max_daily_gain` | 5.306 / 54.3 | 5.306 / 6.1 |
| `max_daily_loss` | -1.904 / 93.7 | -7.354 / 63.1 |
| `median_abs_deviation` | 0.868 / 21.7 | 0.867 / 16.4 |
| `median_return` | -0.265 / 23.3 | 0.089 / 61.0 |
| `return_zscore` | -0.176 / 43.5 | -0.238 / 38.9 |
| `skewness` | 1.502 / 94.0 | -0.321 / 22.7 |

#### 3.2 `tail_risk`: BUILT 2026-12-10, awaiting Owner review

- The drawdown path is W+1 prices; ulcer and pain average over all W+1 points.
- A repeated high counts as a new peak, so duration restarts at 0.
- Proposed line colors (red family) are in each file's `SPEC`, to be approved.
- Unused placeholders not in the catalog: `cornish_fisher_var.py`, `cvar_95.py`, `hill_tail_index.py`, `var_95.py`, `var_99.py`.
- Memory: about 70 MB per metric at W=252 and up to 550 MB at W=2520 (AAPL full history). Revisit under D12 in Phase 6.
- Still to do from the group loop: sanity table on a second ticker, UI check.

**Sanity table, AAPL, data to 2026-12-04** (latest raw / latest percentile)

| Metric | W=30 | W=252 |
|---|---|---|
| `max_drawdown` | 4.88 / 15.7 | 13.18 / 8.9 |
| `current_drawdown` | 3.53 / 41.2 | 3.53 / 22.5 |
| `drawdown_duration` | 5.00 / 34.8 | 5.00 / 17.8 |
| `ulcer_index` | 1.84 / 15.4 | 6.04 / 16.9 |
| `pain_index` | 1.31 / 18.1 | 4.63 / 19.2 |

#### 3.3 `risk_adjusted`: BUILT 2026-12-10, awaiting Owner review

- No risk-free rate. Sharpe and Sortino are annualized; Calmar, Martin and gain-to-pain are not.
- Martin divides return by the ulcer index with both as fractions (to be confirmed; percentiles are the same either way).
- At W=1, Calmar and gain-to-pain can only be -1 or blank.
- The Martin file keeps the placeholder name `martin.py` (id `martin_ratio`).
- Proposed line colors (green family) are in each file's `SPEC`, to be approved.
- Unused placeholders not in the catalog: `kappa_3.py`, `omega.py`, `probabilistic_sharpe.py`, `rachev.py`, `sterling.py`.
- Still to do from the group loop: sanity table on a second ticker, UI check.

**Sanity table, AAPL, data to 2026-12-04** (latest raw / latest percentile)

| Metric | W=30 | W=252 |
|---|---|---|
| `sharpe` | -0.09 / 37.2 | 0.93 / 52.8 |
| `sortino` | -0.15 / 36.9 | 1.36 / 51.9 |
| `calmar` | -0.12 / 36.5 | 1.68 / 61.8 |
| `martin_ratio` | -0.33 / 35.2 | 3.67 / 59.3 |
| `gain_to_pain` | -0.01 / 37.2 | 0.18 / 53.3 |

#### 3.4 `serial_dependence`: BUILT 2026-12-10, awaiting Owner review

- Runs test: unchanged days are left out of the up/down sequence (to be confirmed by the Owner).
- Autocorrelation and clustering use the W-1 neighbouring pairs inside the window.
- Trend efficiency is exactly 1 for one-way windows, so rounding noise cannot split ties.
- Very small windows are not meaningful: autocorrelation at W=3 can only be about -1 or +1, runs test at W=2 is always blank, and trend efficiency at W=1 is 1 or blank.
- The runs test file keeps the placeholder name `runs_test.py` (id `runs_test_z`).
- Proposed line colors (indigo family) are in each file's `SPEC`, to be approved.
- Unused placeholders not in the catalog: `arch_lm.py`, `autocorr_lag5.py`, `dfa.py`, `hurst.py`, `ljung_box.py`, `permutation_entropy.py`, `variance_ratio.py`.
- Still to do from the group loop: sanity table on a second ticker, UI check.

**Sanity table, AAPL, data to 2026-12-04** (latest raw / latest percentile)

| Metric | W=30 | W=252 |
|---|---|---|
| `autocorr_lag1` | -0.270 / 6.5 | -0.016 / 26.8 |
| `volatility_clustering` | 0.069 / 69.1 | 0.037 / 28.9 |
| `runs_test_z` | 0.829 / 79.9 | 1.519 / 87.7 |
| `trend_efficiency` | 0.017 / 5.0 | 0.070 / 43.4 |

#### 3.5 `volume_liquidity`: BUILT 2026-12-10, awaiting Owner review

- Roll spread: sample covariance of the W-1 neighbouring pairs inside the window.
- Amihud skips zero-volume days. Its values can be tiny (AAPL about 1e-6), so Phase 2 number formatting must not show them as 0.00.
- Blank share of days on AAPL (W=30 / W=252): Roll 48% / 64%.
- Proposed line colors (magenta/pink family) are in each file's `SPEC`, to be approved.
- Still to do from the group loop: sanity table on a second ticker, UI check.

**Sanity table, AAPL, data to 2026-12-04** (latest raw / latest percentile)

| Metric | W=30 | W=252 |
|---|---|---|
| `dollar_volume` | 4.124e+12 / 98.6 | 3.58e+12 / 98.2 |
| `relative_volume_zscore` | -0.7692 / 20.9 | -0.6119 / 27.6 |
| `volume_volatility` | 0.3491 / 32.5 | 0.4549 / 36.2 |
| `amihud_illiquidity` | 6.69e-07 / 0.7 | 7.77e-07 / 0.3 |
| `roll_spread` | 1.651 / 57.6 | 0.4036 / 16.9 |
| `volume_return_correlation` | 0.6929 / 79.7 | 0.4815 / 20.8 |
| `up_down_volume_ratio` | 0.5599 / 6.8 | 1.071 / 48.9 |

### Phase 4: Benchmark and market-relative group

**DEFERRED 2026-12-11 (Owner):** the 9 market-relative metrics are not being built for now, since only ETF data (no direct index data) is available. The steps below are kept in case this is revisited.

**P4.1 Benchmark data.** *(OWNER DECISION D11: which benchmark(s), and whether the user can choose.)*
- *Tasks:* fetch benchmark prices (default SPY) through the existing Tiingo client; align to the stock's dates on common trading days only; compute benchmark returns. Confirm Tiingo coverage for the benchmark first and record its start date (market-relative metrics are blank before it).
- *Done when:* Gate A passes for the alignment code, including mismatched calendars, missing days and a benchmark that starts later than the stock.

**P4.2 Pipeline and contract changes.** Add `needs_benchmark` to `MetricSpec`; extend `compute_metric_frame` to accept benchmark returns; keep every existing call working unchanged. Gate A, including parity (A8).

**P4.3 The nine metrics,** one at a time, with Gate A: `beta`, `downside_beta`, `correlation`, `r_squared`, `idiosyncratic_vol`, `tracking_error`, `information_ratio`, `up_capture`, `down_capture`. Beta and R² come from covariance, variance and correlation directly. **No regression fitting** (R2).

**P4.4 UI:** a benchmark control (per D11), enabling the picker entries, and a notice when the benchmark covers fewer dates than the stock.
- **CHECKPOINT: Owner.**

### Phase 5: Product features

Each item below is its own mini-cycle (build, Gate, Owner checkpoint). Order can change by Owner decision.

| Item | Notes |
|---|---|
| Saved views and presets | Save and restore the selected metrics, window and panel state. Presets such as "Volatility estimators". |
| Add pane | A second synced overlay chart with its own metric set. |
| Correlation view | A secondary view showing which selected metrics move together, to flag redundant lines. |
| Heatmap and scorecard views | Secondary views reading the same pipeline output. |
| Composite regime banner | The plain-English summary. Needs explicit rules for what counts as "high" or "low". Those thresholds are chosen numbers, so they need an OWNER DECISION and clear labeling (R2 applies to metrics, but a display band is a user-facing convention and must be shown as such). |
| Per-metric reference lines | For metrics with an `anchor` value. |

### Phase 6: Hardening and release

- **Performance:** measure fetch, compute and render separately; add `core/cache.py` only if a measured budget (D12) is missed.
- **Errors and empty states:** every failure shows a clear message in the existing style (today's `st.error` pattern).
- **Documentation:** README, this plan updated to reality, a short user-facing "how percentiles work" page.
- **Deployment:** do not use Streamlit Community Cloud for a paid product (its terms restrict commercial use, and apps sleep). Self-host with a custom domain.
- **Data licensing:** confirm that the Tiingo license allows displaying data to paying users.
- **Browser automation (D13):** if approved, add screenshot regression tests.
- **Final regression:** the full suite, the full visual checklist in both themes, and a fresh-clone run.

---

## 11. UI iteration loop and change requests

The Owner can ask for a UI change **at any time**, in any phase. It must always be possible, and always be controlled.

**The loop:**

1. **Request.** The Owner describes the change (words, a sketch, or a screenshot with notes). It is logged in `docs/CHANGELOG.md` as `CR-<number>` with the date.
2. **Clarify.** The contributor restates the change in one or two sentences and asks about anything ambiguous. If the change touches the frozen style (7.2), it must say so and wait for an explicit "style change approved" from the Owner.
3. **Implement** in `ui/` only. Do not change `core/` for a UI request unless the change cannot be made otherwise (then say so first).
4. **Gate B.** Run the UI gate. Capture new screenshots in both themes.
5. **Show.** Send the screenshots with a plain description of what changed.
6. **Decide.** The Owner approves (the CR is closed), or sends follow-ups (back to step 1 with `CR-<number>.1`).

**Rules:**

- One change request per change. Do not bundle unrelated tweaks.
- Do not "improve" things nobody asked for. Suggestions go in a note for the Owner, not into the code.
- Requests made in the middle of a metric phase are fitted in before the next checkpoint, not silently dropped and not allowed to derail the current task.
- Style exceptions are recorded explicitly: `STYLE-EXCEPTION: <what>, approved <date>`. Without that line, a style change is a defect.

**Exit condition for the Phase 2 loop:** the Owner writes "UI v1 accepted".

---

## 12. Working agreement: when to ask, what to send

### 12.1 Always stop and ask when

- A definition in the catalog is ambiguous, or a formula seems to need a chosen number (R2).
- A UI element you need does not exist in the Aurora system (7.2).
- A test result surprises you and you cannot explain it.
- A requested change conflicts with a rule in section 2.
- You need a file, data sample or credential you do not have.
- Two reasonable designs exist and the choice affects how the product feels.

### 12.2 How to ask

Use this shape so the answer can be quick:

> **Question:** one sentence.
> **Context:** which step, which file.
> **Options:** A, B (and C), each with one line of consequence.
> **My recommendation:** which and why.
> **Blocks:** what cannot proceed until answered.

Record answers in the open-decisions register (section 13) with a date.

### 12.3 Files needed right now (to start Phase 0.3 and Phase 2)

| File | Why |
|---|---|
| The **current `app.py`** (the version that is actually running with the new pipeline) | The copy used while planning was the pre-refactor version. |
| `ui/charts/theme.py` | Shared chart styling |
| `ui/charts/price_chart.py` | The pinned price chart |
| `ui/charts/crosshair_sync.py` | The crosshair script, which will also host the resize handling |
| `ui/charts/percentile_charts.py` | Already seen; resend only if changed |
| `ui/styles.css`, `ui/state.py`, `ui/monitor.py` | If they contain anything beyond placeholders |
| `ui/components/*` | The existing inputs and any component files with content |
| `exports/zip_export.py` and `exports/csv_export.py` | To keep the ZIP stable while adding metrics |
| `.streamlit/config.toml` | Theme and server settings |
| Dark and light **screenshots** of the running app at 1440 px wide | The visual baseline |
| Output of `python --version` and `pip list` | To match the real environment (tests so far ran on pandas 3.0.6 and numpy 2.5.4, while `requirements.txt` pins pandas 3.1.1 and numpy 2.5.5) |

---

## 13. Open decisions register

Status key: **OPEN** (waiting for the Owner), **DECIDED** (answer recorded). Recommendations are only recommendations.

| ID | Question | Options | Recommendation | Blocks | Status |
|---|---|---|---|---|---|
| D1 | Put the automated tests into the repo (`tests/`, `requirements-dev.txt`)? They are developer tools only. End users never see or run them. | Yes / No | **Yes.** Without them nobody else can run the gate in section 9. | P0.6 and every Gate | **DECIDED 2026-12-10:** No test files in the repo or in deliveries. Tests are written and run in the contributor's sandbox; results are reported. |
| D2 | Hide percentiles until there is enough history? Today the first readings are 100, 50, 33.3 because almost nothing is being compared. `PERCENTILE_MIN_HISTORY` is 1. | Keep 1 (matches today) / set 252 | **252.** Early readings are not meaningful. Values shown later do not change. | P2.3 | **DECIDED 2026-12-10:** Keep `PERCENTILE_MIN_HISTORY = 1`. Percentiles are not hidden. |
| D3 | How do the 51 new metrics get line colors without changing the palette? | (a) Owner assigns each, (b) one hue family per group from the approved palette plus dash or lightness to tell members apart, (c) automatic assignment from the approved palette when selected, with the three originals fixed | **(b)** for stability, or (c) as the simplest start. Never new hues. | P1.2 (SPEC needs a color) | **DECIDED 2026-12-10:** (b). One color family per group. New colors allowed if they fit the existing look (see STYLE-EXCEPTION below). |
| D4 | What happens to the existing 4 KPI cards and the concentric percentile snapshot? The target image shows neither. | (a) Remove both, (b) keep KPI cards for the first selected metrics and replace the snapshot with a list, (c) keep both for the three default metrics only | **(b).** The concentric rings stop being readable beyond three metrics. | P2.7 | **DECIDED 2026-12-10:** (b). To be reconfirmed against the target image, which shows no cards. |
| D5 | How should the left panel behave when closed? And what state at load? | (a) Fully hidden, with a small handle to reopen, (b) slim icon rail; load state expanded or collapsed | **(a)** with load state **expanded** on wide screens. | P2.1, P2.2 | **DECIDED 2026-12-10:** (a). Fully hidden with a reopen handle; expanded at load on wide screens. |
| D6 | Display names and icons for the seven groups in the panel. | Use catalog names / custom labels | Catalog names, with icons from the icon family already in the app. | P2.2 | **DECIDED 2026-12-10:** Catalog group names, existing icon family. |
| D7 | With exactly one metric visible, keep today's soft area fill under the line? | Yes / lines only always | **Yes** with one metric, lines only with two or more, matching both the current app and the target image. | P2.3 | **DECIDED 2026-12-10:** Area fill with one metric, lines only with two or more. |
| D8 | Must the light theme stay fully supported? | Yes / dark only | **Yes.** It exists today. Dropping it is a product decision. | Every UI gate | OPEN |
| D9 | Which screen widths must work? | 1280 to 1920 desktop only / also tablet / also phone | Desktop 1280 to 1920 first; revisit later. | B5 | OPEN |
| D10 | What does the ZIP export contain for the new metrics? | Only the three originals / the selected metrics / all computed metrics | The three originals unchanged **plus** the selected metrics, one file each. | P2.8 | OPEN |
| D11 | Benchmark for market-relative metrics. | SPY fixed / user selectable | SPY fixed first. | Phase 4 | OPEN |
| D12 | Performance budget. | Owner sets numbers | Compute with 10 visible metrics under 2 s excluding network; toggling a metric under 0.5 s. | B8, P6 | OPEN |
| D13 | Add browser automation (for example Playwright) for screenshot and interaction tests? | Yes / No | **Yes**, in Phase 6 at the latest. It makes B5 and B6 repeatable. | Phase 6 | OPEN |

STYLE-EXCEPTION: new metric line colors that fit the existing look, approved 2026-12-10. Applies to metric lines only. The Owner reviews them at the palette lock.

---

## 14. Risk register

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| K1 | Plotly charts do not redraw after the left panel toggles, because Streamlit fires no window resize event. | Charts look broken after closing or opening the panel. | Spike P2.1 before building on it; fall back to a resize observer in the injected script. |
| K2 | Every Streamlit widget click reruns the script. Toggling metrics could refetch data or feel slow. | Laggy picker. | Cache data fetches; compute only visible metrics; measure against D12. |
| K3 | The crosshair script depends on the page's DOM structure. A layout change could break it. | Crosshair desynchronizes. | Test B6 after every layout change; document the script's assumptions in P2.4. |
| K4 | The 53-metric list is large, and several metrics are near-duplicates, so overlays can look cluttered. | Confusing charts. | Soft cap on visible metrics, legend hover highlighting, and the correlation view in Phase 5. |
| K5 | Style drift: small unnoticed color or spacing changes accumulate. | The product loses its feel. | Palette lock test, baseline screenshots, Gate B7. |
| K6 | Early or illiquid history gives unreliable statistics, and 1984-85 range data is bad. | Wrong-looking early values. | Validation flags, minimum windows, D2. |
| K7 | Environment mismatch: tests ran on pandas 3.0.6 while the project pins 3.1.1. | A subtle version difference. | Run the suite in the project's real environment during P0.6 and at every hand-off. |
| K8 | Data licensing and hosting terms for a paid product. | Cannot launch commercially. | Phase 6 review; do not use Community Cloud for a paid product. |
| K9 | Tiingo coverage for the benchmark or some tickers may differ. | Blanks in market-relative metrics. | Check in P4.1 and show a clear notice. |

---

## 15. Glossary, conventions, data caveats

**Glossary**

- **Percentile (here):** the share of the stock's own past readings that are at or below today's reading, with ties split evenly. Computed using only data up to the date.
- **Window (W):** the number of rows the user chose for the rolling calculation. It is a user input and is not fixed at 252. (`252` appears only as the number of trading days used to annualize.)
- **Raw value:** the metric before ranking (for example 21.05% volatility).
- **Warm-up:** the first rows before a metric has enough history. These are blank.
- **Flagged row:** a day whose open, high, low or close cannot be trusted for range-based metrics.
- **Coarse metric:** a metric with many ties or blanks, so its percentile moves in steps.
- **Gate:** the checklist a change must pass before acceptance.

**Conventions** (full detail in `docs/metrics_catalog.md`)

- Returns are simple returns on `adjClose`. Windows use the last `W` returns, which needs `W + 1` prices.
- Standard deviations use the sample formula (n minus 1).
- Percent metrics are already multiplied by 100.
- Annualization multiplies by 252 (or its square root). It never changes a percentile.
- A metric is blank where it is undefined. It is never forced to 0.
- Drawdown values are positive depths.
- Up and down days are split at a return of zero. No risk-free rate is subtracted.

**Data caveats**

- 27 AAPL days between 1984-11-26 and 1985-10-30 have high equal to low (close-only data).
- Volume uses split-adjusted `adjVolume`; dollar volume uses raw `close x volume`.
- Reading saved CSVs back with pandas needs `float_precision="round_trip"`, otherwise the last digits shift and ties can rank differently.
- The sample environment used pandas 3.x and numpy 2.x. Check `requirements.txt` for exact pins.

---

## 16. Appendix: checklists and templates

### Appendix A: UI visual and interaction checklist (Gate B5, B6, B7)

Do all of this in **dark and light**, at **1280, 1440 and 1920 px**.

- [ ] Header row: all inputs aligned and sized as before; Compute and theme toggle work.
- [ ] Left panel closes and opens ten times in a row. The header row, cards, price chart and overlay chart all resize each time. No overlap, no horizontal scrollbar.
- [ ] Charts have the correct width right after each toggle (check the x axis reaches the right edge).
- [ ] Crosshair moves through both charts together, before and after panel toggles.
- [ ] Legend chip hover highlights the right line; click hides and shows it.
- [ ] Toggling any metric updates the chart without a full reload and without refetching data.
- [ ] Default load shows Return, Volatility and Volume with their fixed colors.
- [ ] Readout shows price and each visible metric as "percentile and raw value" with correct formats.
- [ ] Data-quality notice appears only when it should, and flagged dates are shaded.
- [ ] Warm-up period is blank, not zero.
- [ ] Nothing looks different from the existing app except what was requested (compare to baseline).
- [ ] Browser console shows no errors.
- [ ] Style freeze (7.2): no new colors, glows, radii, fonts, icon styles or animations.

### Appendix B: Hand-off report template

```
# Hand-off: <step id and title>

Date:
Author:

## What changed
- Files added:
- Files changed:
- Files removed:

## Gate results
- A1 static check:            pass / fail
- A2 hand-calculated values:  pass / fail   (n tests)
- A3 independent reference:   pass / fail   (n tests)
- A4 no look-ahead:           pass / fail   (n cut points, n future rewrites)
- A5 edge cases:              pass / fail   (list)
- A6 flagged rows:            pass / fail / n.a.
- A7 contract:                pass / fail
- A8 parity:                  pass / fail / n.a.
- A9 mutation check:          n injected / n caught   (list any survivors and why)
- A10 / B9 full suite:        n passed, n skipped, 0 failed
- B-series (UI):              B1 .. B8 pass / fail, with screenshots attached

## Evidence
- Sanity table (metrics) / screenshots (UI)

## Known limitations

## Decisions I made that the Owner should confirm

## Questions for the Owner
```

### Appendix C: Pull request checklist

- [ ] The change maps to a step in section 10 (or a logged CR).
- [ ] No rule in section 2 is broken. R1 and R2 are checked explicitly.
- [ ] New or changed files have tests; the whole suite passes.
- [ ] Moves were done with `git mv`. Each commit does one thing.
- [ ] No secrets, caches or exported ZIPs are committed.
- [ ] The hand-off report (Appendix B) is attached.
- [ ] The change log (`docs/CHANGELOG.md`) is updated.
- [ ] Open questions are recorded in section 13, not buried in code comments.
