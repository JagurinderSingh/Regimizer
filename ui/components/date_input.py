"""Streamlit calendar date-picker widgets whose range follows the selected ticker.

The pickers are locked until a valid ticker is chosen. Once it is, both pickers
are limited to that ticker's data coverage (registry ``startDate`` .. ``endDate``)
and pre-select the full coverage, so the user never has to look it up.

Rendering note
--------------
Streamlit's built-in ``st.date_input`` lists only ~20 years in its year dropdown (hard-coded
in its frontend), which hides the early years of long-history tickers. The widgets here are
therefore drawn by a small self-contained ``st.components.v2`` component written in plain
JavaScript (no external libraries, no build step, nothing to host). Its month/year dropdowns
span the ticker's whole coverage window, and it is styled from the app's theme tokens so it
follows dark/light mode. Requires Streamlit >= 1.67 (components v2).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Mapping

import pandas as pd
import streamlit as st

# Used only when the registry has no (or unusable) coverage dates for a ticker.
FALLBACK_MIN_DATE = date(1970, 1, 1)

# Empty-state placeholder text: True -> "YYYY / MM / DD", False -> "yyyy / mm / dd".
UPPERCASE_PLACEHOLDER = True

_COMPONENT_NAME = "regimizer_date_picker"

# ----------------------------------------------------------------------------------------
# Front-end assets (inline; embedded so the module is the only file to deploy).
# ----------------------------------------------------------------------------------------
_PICKER_CSS = r"""
/* Regimizer date picker. Every colour comes from the app's theme tokens (the CSS custom
 * properties set on :root by inject_theme_css), so dark / light switching is automatic.
 * The fallbacks after each comma are the dark-theme values, used only if a token is missing. */

:host { display: block; }

*, *::before, *::after { box-sizing: border-box; }

.dp {
  --dp-bg-input: var(--bg-input, #0C0C10);
  --dp-bg-surface: var(--bg-surface, #18181F);
  --dp-bg-elevated: var(--bg-elevated, #111116);
  --dp-border: var(--border-subtle, #2A2C38);
  --dp-border-active: var(--border-active, #383A47);
  --dp-text: var(--text-primary, #F5F5F8);
  --dp-text-2: var(--text-secondary, #C3C4D1);
  --dp-muted: var(--text-muted, #A8A9BA);
  --dp-accent: var(--accent-primary, #8B5CF6);
  --dp-accent-text: var(--accent-text, #C4B5FD);
  --dp-gradient: var(--accent-gradient, linear-gradient(135deg, #8B5CF6 0%, #D946EF 100%));
  --dp-shadow-pop: var(--shadow-pop, 0 24px 56px -12px rgba(0, 0, 0, 0.75));
  --dp-seg-focus-bg: var(--dp-accent);   /* highlight of the segment being edited */
  --dp-seg-focus-fg: #FFFFFF;
  --dp-today: #C53948;                   /* underline marking today's date */

  position: relative;
  width: 100%;
  font-family: var(--font, 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif);
  font-size: 14px;
  color: var(--dp-text);
  -webkit-font-smoothing: antialiased;
  text-align: left;
}

/* ---------- label (matches the app's other widget labels) ---------- */
.dp-label {
  min-height: 20px;
  margin: 0 0 6px;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.6;
  letter-spacing: 0.01em;
  color: var(--dp-text-2);
}

/* ---------- field ---------- */
.dp-field {
  position: relative;
  display: flex;
  align-items: center;
  height: 44px;
  padding: 0 8px 0 13px;
  background-color: var(--dp-bg-input);
  border: 1px solid var(--dp-border);
  border-radius: 12px;
  cursor: text;
  transition: border-color 160ms ease-out, box-shadow 160ms ease-out;
}
.dp-field:hover { border-color: var(--dp-border-active); }
.dp-field:focus-within {
  border-color: var(--dp-accent);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--dp-accent) 18%, transparent);
}

.dp-segs { display: flex; align-items: center; flex: 1 1 auto; min-width: 0; height: 100%; white-space: nowrap; }
.dp-seg {
  display: block;
  padding: 0 2px;
  border-radius: 4px;
  font-size: 14px;
  font-weight: 500;
  line-height: 1.4;
  color: var(--dp-text);
  caret-color: transparent;
  outline: none;
  cursor: text;
  -webkit-user-select: none;
  user-select: none;
  white-space: pre;
}
.dp-seg[data-empty]::before { content: attr(data-ph); }
.dp-seg:focus { background-color: var(--dp-seg-focus-bg); color: var(--dp-seg-focus-fg); }
.dp-lit { font-size: 14px; font-weight: 400; line-height: 1.4; color: var(--dp-muted); }

.dp-iconbtn {
  display: flex; align-items: center; justify-content: center;
  flex: none;
  width: 24px; height: 24px;
  margin: 0 0 0 4px; padding: 0;
  background: transparent; border: 0; border-radius: 8px;
  color: var(--dp-muted);
  cursor: pointer;
  transition: color 160ms ease-out;
}
.dp-iconbtn svg { width: 16px; height: 16px; fill: currentColor; }
.dp-iconbtn:hover { color: var(--dp-accent-text); }
.dp-iconbtn:focus-visible { outline: 2px solid var(--dp-accent); outline-offset: 1px; }

.dp-err { display: flex; align-items: center; flex: none; color: var(--dp-muted); margin-left: 4px; cursor: help; }
.dp-err[hidden] { display: none; }
.dp-err svg { width: 16px; height: 16px; fill: currentColor; }

/* ---------- locked (no valid ticker yet) ---------- */
.dp-locked .dp-field { opacity: 0.75; cursor: not-allowed; }
.dp-locked .dp-lit, .dp-locked .dp-iconbtn { color: var(--dp-text-2); }
.dp-locked .dp-field *, .dp-locked .dp-iconbtn { cursor: not-allowed; }

/* ---------- popover ---------- */
.dp-pop {
  position: fixed;
  z-index: 1000060;
  width: 238px;
  padding: 6px;
  background-color: var(--dp-bg-elevated);
  color: var(--dp-text);
  border: 1px solid var(--dp-border-active);
  border-radius: 16px;
  box-shadow: var(--dp-shadow-pop);
}
.dp-pop[hidden] { display: none; }

.dp-head { display: flex; align-items: center; gap: 8px; height: 30.4px; }
.dp-center { display: flex; align-items: center; justify-content: center; gap: 2px; flex: 1 1 auto; min-width: 0; }
.dp-selwrap { position: relative; }

.dp-nav, .dp-sel {
  display: flex; align-items: center; justify-content: center;
  margin: 0; background: transparent; border: 0; border-radius: var(--r-sm, 10px);
  color: var(--dp-text);
  font-family: inherit;
  cursor: pointer;
  transition: background-color 120ms ease-out;
}
.dp-nav { width: 24px; height: 24px; padding: 1px 6px; flex: none; }
.dp-nav svg { width: 16px; height: 16px; flex: none; fill: currentColor; }
.dp-sel { height: 30.4px; padding: 4px; font-size: 14px; font-weight: 500; line-height: 1.6; gap: 2px; }
.dp-chev { width: 16px; height: 16px; fill: currentColor; color: color-mix(in srgb, var(--dp-muted) 85%, transparent); flex: none; }
.dp-nav:hover:not(:disabled), .dp-sel:hover { background-color: var(--dp-bg-surface); }
.dp-nav:disabled { color: var(--dp-muted); opacity: 0.8; cursor: default; }
.dp-nav:focus-visible, .dp-sel:focus-visible, .dp-day:focus-visible {
  outline: 2px solid var(--dp-accent); outline-offset: 0;
}

/* ---------- day grid ---------- */
.dp-pop table { width: 224px; border-collapse: separate; border-spacing: 0; table-layout: fixed; }
.dp-pop th {
  width: 32px; padding: 8px 0 6px;
  font-size: 14px; font-weight: 600; line-height: 22.4px; text-align: center;
  color: var(--dp-muted);
}
.dp-pop td { width: 32px; height: 32px; padding: 0; text-align: center; }
.dp-day {
  display: block; width: 24px; height: 24px; margin: 0 auto; padding: 0;
  background: transparent; border: 0; border-radius: var(--r-sm, 10px);
  font-family: inherit; font-size: 14px; font-weight: 400; line-height: 22.4px; text-align: center;
  color: var(--dp-text);
  cursor: pointer;
  font-variant-numeric: normal;
}
.dp-day:hover:not(:disabled) { background-color: color-mix(in srgb, var(--dp-accent) 18%, transparent); }
.dp-day.dp-out, .dp-day.dp-dis { color: var(--dp-muted); opacity: 0.9; }
.dp-day.dp-dis { cursor: default; }
.dp-day.dp-today { text-decoration: underline; text-decoration-color: var(--dp-today); text-decoration-thickness: 2px; text-underline-offset: 3px; }
.dp-day.dp-sel-day, .dp-day.dp-sel-day:hover:not(:disabled) {
  background: var(--dp-gradient);
  color: #FFFFFF;
  font-weight: 600;
  opacity: 1;
}

/* ---------- month / year dropdown lists ---------- */
.dp-list {
  position: absolute; z-index: 5; top: calc(100% + 4px); left: 50%; transform: translateX(-50%);
  min-width: 100%; max-height: min(300px, 60vh); overflow-y: auto; overscroll-behavior: contain;
  padding: 4px;
  background-color: var(--dp-bg-elevated);
  border: 1px solid var(--dp-border-active);
  border-radius: 12px;
  box-shadow: var(--dp-shadow-pop);
  scrollbar-width: thin;
  scrollbar-color: var(--dp-border-active) transparent;
}
.dp-list[data-kind="month"] { max-height: min(380px, 60vh); }   /* all 12 months visible without scrolling */
.dp-opt {
  padding: 4px 12px; border-radius: 8px;
  font-size: 14px; font-weight: 400; line-height: 22.4px; white-space: nowrap; text-align: center;
  color: var(--dp-text);
  cursor: pointer; outline: none;
}
.dp-opt:hover:not(.dp-optdis), .dp-opt:focus-visible { background-color: color-mix(in srgb, var(--dp-accent) 18%, transparent); }
.dp-opt.dp-cur { background-color: color-mix(in srgb, var(--dp-accent) 28%, transparent); font-weight: 600; }
.dp-opt.dp-optdis { color: var(--dp-muted); opacity: 0.9; cursor: default; }

@media (prefers-reduced-motion: reduce) {
  .dp-field, .dp-iconbtn, .dp-nav, .dp-sel { transition: none; }
}
"""

_PICKER_JS = r"""
/* Regimizer date picker -- plain JavaScript, no dependencies.
 *
 * Runs as a Streamlit "components v2" module. The month / year dropdowns cover the
 * whole [min, max] range the Python side passes in, so there is no 20-year cap.
 * State sent back to Python: `value` = "YYYY-MM-DD" or null.
 */

const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
  "August", "September", "October", "November", "December"];
const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const DOW_LETTERS = ["S", "M", "T", "W", "T", "F", "S"];
const FALLBACK_MIN = "1970-01-01";
const COMMIT_DEBOUNCE_MS = 250;
const DESTROY_GRACE_MS = 1500;

const ICON = {
  calendar: "M20 3h-1V1h-2v2H7V1H5v2H4c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 18H4V10h16v11zm0-13H4V5h16v3z",
  back: "M19 11H7.83l4.88-4.88c.39-.39.39-1.03 0-1.42a.996.996 0 00-1.41 0l-6.59 6.59a.996.996 0 000 1.41l6.59 6.59a.996.996 0 101.41-1.41L7.83 13H19c.55 0 1-.45 1-1s-.45-1-1-1z",
  forward: "M5 13h11.17l-4.88 4.88c-.39.39-.39 1.03 0 1.42.39.39 1.02.39 1.41 0l6.59-6.59a.996.996 0 000-1.41l-6.58-6.6a.996.996 0 10-1.41 1.41L16.17 11H5c-.55 0-1 .45-1 1s.45 1 1 1z",
  chevron: "M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6 1.41-1.41z",
  error: "M11 15h2v2h-2zm0-8h2v6h-2zm.99-5C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8z",
};

/* ------------------------------------------------------------------ pure date helpers */

const pad = (n, w) => String(n).padStart(w, "0");
const isLeap = (y) => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
const daysIn = (y, m) => [31, isLeap(y) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1];
const toISO = (y, m, d) => `${pad(y, 4)}-${pad(m, 2)}-${pad(d, 2)}`;

function parseISO(s) {
  if (typeof s !== "string") return null;
  const hit = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s.trim());
  if (!hit) return null;
  const y = +hit[1], m = +hit[2], d = +hit[3];
  if (y < 1 || m < 1 || m > 12 || d < 1 || d > daysIn(y, m)) return null;
  return { y, m, d };
}

/* Day of week, 0 = Sunday (Sakamoto). Avoids Date quirks for years < 100. */
function weekday(y, m, d) {
  const t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4];
  const yy = m < 3 ? y - 1 : y;
  return (yy + Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400) + t[m - 1] + d) % 7;
}

function dow(iso) { const p = parseISO(iso); return weekday(p.y, p.m, p.d); }

function addDays(iso, n) {
  const p = parseISO(iso);
  const dt = new Date(0);
  dt.setUTCFullYear(p.y, p.m - 1, p.d);
  dt.setUTCHours(0, 0, 0, 0);
  dt.setTime(dt.getTime() + n * 86400000);
  return toISO(dt.getUTCFullYear(), dt.getUTCMonth() + 1, dt.getUTCDate());
}

/* Move by whole months, keeping the day when possible (Jan 31 + 1 month -> Feb 28/29). */
function addMonths(iso, n) {
  const p = parseISO(iso);
  const idx = p.y * 12 + (p.m - 1) + n;
  const y = Math.floor(idx / 12), m = (idx % 12) + 1;
  return toISO(y, m, Math.min(p.d, daysIn(y, m)));
}

const clampISO = (iso, lo, hi) => (iso < lo ? lo : iso > hi ? hi : iso);

function todayISO() {
  const t = new Date();
  return toISO(t.getFullYear(), t.getMonth() + 1, t.getDate());
}

function normalizeConfig(data) {
  const d = data && typeof data === "object" ? data : {};
  let min = parseISO(d.min) ? d.min : FALLBACK_MIN;
  let max = parseISO(d.max) ? d.max : todayISO();
  if (min > max) { min = FALLBACK_MIN; max = todayISO(); }
  const locked = !!d.locked;
  const initial = !locked && parseISO(d.initial) && d.initial >= min && d.initial <= max ? d.initial : null;
  const label = typeof d.label === "string" ? d.label : "";
  const upper = d.upper !== false;     // placeholder text: YYYY / MM / DD (default) or yyyy / mm / dd
  return { label, locked, min, max, initial, upper, key: [label, locked, min, max, upper].join("|") };
}

/* ------------------------------------------------------------------------- DOM helpers */

const SVG_NS = "http://www.w3.org/2000/svg";
function icon(path, cls) {
  const s = document.createElementNS(SVG_NS, "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("focusable", "false");
  if (cls) s.setAttribute("class", cls);
  const p = document.createElementNS(SVG_NS, "path");
  p.setAttribute("d", path);
  s.appendChild(p);
  return s;
}

function el(tag, attrs, children) {
  const n = document.createElement(tag);
  if (attrs) for (const k of Object.keys(attrs)) {
    const v = attrs[k];
    if (v === false || v == null) continue;
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else n.setAttribute(k, v === true ? "" : v);
  }
  if (children) for (const c of children) if (c) n.appendChild(c);
  return n;
}

/* --------------------------------------------------------------------------- instance */

function createInstance(host, cfg, setStateValue) {
  const inst = {
    cfg, host, setStateValue, destroyed: false, destroyTimer: null,
    v: { y: "", m: "", d: "" },          // segment text ("" = empty)
    typing: { y: false, m: false, d: false },
    open: false, list: null,             // list: null | "month" | "year"
    view: { y: 0, m: 1 },                // month shown in the calendar
    focusISO: null,
    selected: null,                      // valid, in-range ISO of the segments (or null)
    invalid: false,
    lastEmitted: undefined,
    commitTimer: null,
    docCleanups: [],
  };
  const minP = parseISO(cfg.min), maxP = parseISO(cfg.max);

  /* ---------- DOM ---------- */
  const root = el("div", { class: "dp" + (cfg.locked ? " dp-locked" : "") });
  const labelEl = el("div", { class: "dp-label", text: cfg.label });
  const field = el("div", { class: "dp-field", role: "group", "aria-label": cfg.label || "Date" });
  const segEls = {};
  const mkSeg = (k, ph) => {
    const s = el("span", {
      class: "dp-seg", "data-k": k, "data-ph": cfg.upper ? ph : ph.toLowerCase(), role: "spinbutton",
      contenteditable: cfg.locked ? "false" : "true", tabindex: cfg.locked ? "-1" : "0",
      inputmode: "numeric", enterkeyhint: "next", spellcheck: "false", autocorrect: "off",
      autocapitalize: "off", "aria-label": `${{ y: "year", m: "month", d: "day" }[k]}, ${cfg.label}`,
      "aria-disabled": cfg.locked ? "true" : false,
    });
    segEls[k] = s;
    return s;
  };
  const lit = () => el("span", { class: "dp-lit", "aria-hidden": "true", text: "/" });
  const segs = el("div", { class: "dp-segs" }, [mkSeg("y", "YYYY"), lit(), mkSeg("m", "MM"), lit(), mkSeg("d", "DD")]);
  const errIcon = el("span", { class: "dp-err", hidden: true, role: "img" }, [icon(ICON.error)]);
  const calBtn = el("button", {
    class: "dp-iconbtn", type: "button", "aria-label": "Choose date", "aria-haspopup": "dialog",
    "aria-expanded": "false", disabled: cfg.locked,
  }, [icon(ICON.calendar)]);
  field.append(segs, errIcon, calBtn);

  const pop = el("div", { class: "dp-pop", role: "dialog", "aria-modal": "true", "aria-label": "Choose date", hidden: true });
  root.append(labelEl, field, pop);
  host.appendChild(root);
  inst.root = root;

  /* ---------- segments ---------- */
  const SEG_LEN = { y: 4, m: 2, d: 2 };
  const ORDER = ["y", "m", "d"];

  function maxDayNow() {
    const m = +inst.v.m;
    if (!m || inst.v.m.length < 2) return 31;
    const y = inst.v.y.length === 4 ? +inst.v.y : 2000;   // unknown year -> allow Feb 29
    return daysIn(y || 2000, m);
  }

  function renderSegs() {
    for (const k of ORDER) {
      const s = segEls[k];
      const txt = inst.v[k];
      if (s.textContent !== txt) s.textContent = txt;
      s.toggleAttribute("data-empty", txt === "");
      s.setAttribute("aria-valuetext", txt || "empty");
      if (txt && /^\d+$/.test(txt)) s.setAttribute("aria-valuenow", String(+txt)); else s.removeAttribute("aria-valuenow");
    }
    const msg = `Choose a date between ${cfg.min} and ${cfg.max}.`;
    errIcon.hidden = !inst.invalid;
    errIcon.setAttribute("title", msg);
    errIcon.setAttribute("aria-label", msg);
    field.toggleAttribute("data-invalid", inst.invalid);
    field.setAttribute("aria-invalid", inst.invalid ? "true" : "false");
  }

  function setSegsFromISO(iso) {
    const p = parseISO(iso);
    inst.v = p ? { y: pad(p.y, 4), m: pad(p.m, 2), d: pad(p.d, 2) } : { y: "", m: "", d: "" };
    inst.typing = { y: false, m: false, d: false };
  }

  function focusSeg(k) { if (!cfg.locked) segEls[k].focus(); }
  function nextSeg(k) { const i = ORDER.indexOf(k); return ORDER[i + 1] || null; }
  function prevSeg(k) { const i = ORDER.indexOf(k); return ORDER[i - 1] || null; }

  /* Finalise partially typed text when a segment is left. */
  function finishSeg(k) {
    const t = inst.v[k];
    if (!t) { inst.typing[k] = false; return; }
    if (k === "y") {
      inst.v.y = pad(+t, 4);
    } else if (t.length === 1) {
      inst.v[k] = +t === 0 ? "" : pad(+t, 2);
    }
    inst.typing[k] = false;
  }

  function fixDayToMonth() {
    if (inst.v.d.length === 2 && inst.v.m.length === 2) {
      const cap = maxDayNow();
      if (+inst.v.d > cap) inst.v.d = pad(cap, 2);
    }
  }

  function typeDigit(k, ch) {
    let cur = inst.typing[k] ? inst.v[k] : "";
    if (k === "y") {
      if (cur.length >= 4) cur = "";
      cur += ch;
      inst.v.y = cur;
      inst.typing.y = cur.length < 4;
      if (cur.length === 4) fixDayToMonth();      // e.g. 2024-02-29 retyped as 2023 -> 02-28
      afterChange();
      if (cur.length === 4) focusSeg("m");
      return;
    }
    const cap = k === "m" ? 12 : maxDayNow();
    const start = (digit) => {                 // first digit of a fresh buffer
      if (digit === "0") { inst.v[k] = "0"; inst.typing[k] = true; return false; }
      if (+digit * 10 > cap) { inst.v[k] = pad(+digit, 2); inst.typing[k] = false; return true; }
      inst.v[k] = digit; inst.typing[k] = true; return false;
    };
    let done;
    if (!cur) {
      done = start(ch);
    } else {
      const val = +(cur + ch);
      if (val >= 1 && val <= cap) { inst.v[k] = pad(val, 2); inst.typing[k] = false; done = true; }
      else done = start(ch);
    }
    if (k === "m") fixDayToMonth();
    afterChange();
    if (done) { const n = nextSeg(k); if (n) focusSeg(n); }
  }

  function backspace(k) {
    const t = inst.v[k];
    inst.v[k] = t.slice(0, -1);
    inst.typing[k] = inst.v[k] !== "";
    afterChange();
  }

  function stepSeg(k, dir) {
    const ref = parseISO(clampISO(todayISO(), cfg.min, cfg.max));
    const known = inst.v[k].length === SEG_LEN[k];
    if (k === "y") {
      inst.v.y = pad(known ? Math.min(maxP.y, Math.max(minP.y, +inst.v.y + dir)) : ref.y, 4);
    } else if (k === "m") {
      inst.v.m = pad(known ? ((+inst.v.m - 1 + dir + 12) % 12) + 1 : ref.m, 2);
    } else {
      const cap = maxDayNow();
      inst.v.d = pad(known ? ((+inst.v.d - 1 + dir + cap) % cap) + 1 : Math.min(ref.d, cap), 2);
    }
    inst.typing[k] = false;
    fixDayToMonth();
    afterChange(true);
  }

  /* ---------- value evaluation / emission ---------- */
  function evaluate() {
    const { y, m, d } = inst.v;
    inst.selected = null;
    inst.invalid = false;
    let value = null;
    const yearFull = y.length === 4;
    if (yearFull && (+y < minP.y || +y > maxP.y)) inst.invalid = true;
    if (yearFull && m.length === 2 && d.length === 2) {
      const iso = toISO(+y, +m, +d);
      if (parseISO(iso)) {
        if (iso >= cfg.min && iso <= cfg.max) { value = iso; inst.selected = iso; inst.invalid = false; }
        else inst.invalid = true;
      }
    }
    return value;
  }

  function emit(value) {
    if (inst.destroyed) return;
    if (value === inst.lastEmitted) return;
    inst.lastEmitted = value;
    try { inst.setStateValue("value", value); } catch (e) { /* component torn down */ }
  }

  function schedule(value, immediate) {
    if (inst.commitTimer) { clearTimeout(inst.commitTimer); inst.commitTimer = null; }
    if (value === inst.lastEmitted) return;
    if (immediate) { emit(value); return; }
    inst.commitTimer = setTimeout(() => { inst.commitTimer = null; emit(value); }, COMMIT_DEBOUNCE_MS);
  }

  function afterChange(immediate) {
    const value = evaluate();
    renderSegs();
    schedule(value, !!immediate);
    if (inst.open) renderCalendar();
  }

  function flush() {
    if (inst.commitTimer) { clearTimeout(inst.commitTimer); inst.commitTimer = null; }
    emit(evaluate());
  }

  /* ---------- calendar ---------- */
  function anchorISO() {
    if (inst.selected) return inst.selected;
    const { y, m } = inst.v;
    if (y.length === 4 && m.length === 2 && +m >= 1) {
      const probe = toISO(+y, +m, 1);
      if (parseISO(probe)) return clampISO(probe, cfg.min, cfg.max);
    }
    return clampISO(todayISO(), cfg.min, cfg.max);
  }

  function setView(y, m) {
    // clamp the month into [min, max]
    let idx = y * 12 + (m - 1);
    idx = Math.max(minP.y * 12 + (minP.m - 1), Math.min(maxP.y * 12 + (maxP.m - 1), idx));
    inst.view = { y: Math.floor(idx / 12), m: (idx % 12) + 1 };
  }

  function renderCalendar() {
    const { y: vy, m: vm } = inst.view;
    const idx = vy * 12 + (vm - 1);
    const atMin = idx <= minP.y * 12 + (minP.m - 1);
    const atMax = idx >= maxP.y * 12 + (maxP.m - 1);

    const prev = el("button", { class: "dp-nav", type: "button", "aria-label": "Previous month", "data-act": "prev", disabled: atMin }, [icon(ICON.back)]);
    const next = el("button", { class: "dp-nav", type: "button", "aria-label": "Next month", "data-act": "next", disabled: atMax }, [icon(ICON.forward)]);
    const monthBtn = el("button", { class: "dp-sel", type: "button", "data-act": "month", "aria-label": "month", "aria-haspopup": "listbox", "aria-expanded": String(inst.list === "month") }, [
      el("span", { text: MONTHS[vm - 1] }), icon(ICON.chevron, "dp-chev")]);
    const yearBtn = el("button", { class: "dp-sel", type: "button", "data-act": "year", "aria-label": "year", "aria-haspopup": "listbox", "aria-expanded": String(inst.list === "year") }, [
      el("span", { text: String(vy) }), icon(ICON.chevron, "dp-chev")]);
    const mWrap = el("div", { class: "dp-selwrap" }, [monthBtn]);
    const yWrap = el("div", { class: "dp-selwrap" }, [yearBtn]);
    const center = el("div", { class: "dp-center" }, [mWrap, yWrap]);
    const header = el("div", { class: "dp-head" }, [prev, center, next]);

    // weeks
    const first = weekday(vy, vm, 1);
    const total = daysIn(vy, vm);
    const weeks = Math.ceil((first + total) / 7);
    const today = todayISO();
    const tbody = el("tbody");
    const focusISO = inst.focusISO && inst.focusISO.slice(0, 7) === toISO(vy, vm, 1).slice(0, 7) ? inst.focusISO : null;
    const tabTarget = focusISO || (inst.selected && inst.selected.slice(0, 7) === toISO(vy, vm, 1).slice(0, 7) ? inst.selected : null);
    let firstEnabled = null;
    for (let w = 0; w < weeks; w++) {
      const tr = el("tr", { role: "row" });
      for (let c = 0; c < 7; c++) {
        const offset = w * 7 + c - first + 1;
        const iso = addDays(toISO(vy, vm, 1), offset - 1);
        const p = parseISO(iso);
        const outside = offset < 1 || offset > total;
        const disabled = iso < cfg.min || iso > cfg.max;
        const sel = iso === inst.selected;
        const cls = ["dp-day"];
        if (outside) cls.push("dp-out");
        if (disabled) cls.push("dp-dis");
        if (sel) cls.push("dp-sel-day");
        if (iso === today) cls.push("dp-today");
        if (!disabled && !firstEnabled && !outside) firstEnabled = iso;
        const b = el("button", {
          class: cls.join(" "), type: "button", "data-iso": iso, text: String(p.d),
          disabled: disabled, tabindex: "-1",
          "aria-label": `${WEEKDAYS[weekday(p.y, p.m, p.d)]}, ${MONTHS[p.m - 1]} ${p.d}, ${p.y}${sel ? " selected" : ""}`,
          "aria-pressed": sel ? "true" : false,
        });
        tr.appendChild(el("td", { role: "gridcell", "aria-selected": sel ? "true" : false }, [b]));
      }
      tbody.appendChild(tr);
    }
    const thead = el("thead", { "aria-hidden": "true" }, [el("tr", null, DOW_LETTERS.map((l) => el("th", { text: l })))]);
    const table = el("table", { role: "grid", "aria-label": `${MONTHS[vm - 1]} ${vy}` }, [thead, tbody]);

    pop.replaceChildren(header, table);
    // roving tabindex
    const target = tabTarget || firstEnabled;
    const tb = target && pop.querySelector(`[data-iso="${target}"]:not([disabled])`);
    if (tb) tb.setAttribute("tabindex", "0");
    if (inst.list) renderList();
    place();
  }

  function renderList() {
    pop.querySelectorAll(".dp-list").forEach((n) => n.remove());
    if (!inst.list) return;
    const { y: vy, m: vm } = inst.view;
    const items = [];
    if (inst.list === "month") {
      for (let m = 1; m <= 12; m++) {
        const idx = vy * 12 + (m - 1);
        const off = idx < minP.y * 12 + (minP.m - 1) || idx > maxP.y * 12 + (maxP.m - 1);
        items.push({ label: MONTHS[m - 1], value: m, current: m === vm, disabled: off });
      }
    } else {
      for (let y = minP.y; y <= maxP.y; y++) items.push({ label: String(y), value: y, current: y === vy, disabled: false });
    }
    const list = el("div", { class: "dp-list", role: "listbox", "aria-label": inst.list, "data-kind": inst.list });
    for (const it of items) {
      list.appendChild(el("div", {
        class: "dp-opt" + (it.current ? " dp-cur" : "") + (it.disabled ? " dp-optdis" : ""), role: "option",
        "data-v": String(it.value), "aria-selected": it.current ? "true" : "false",
        "aria-disabled": it.disabled ? "true" : false, tabindex: it.current ? "0" : "-1", text: it.label,
      }));
    }
    const wrap = pop.querySelector(inst.list === "month" ? ".dp-selwrap:nth-child(1)" : ".dp-selwrap:nth-child(2)");
    wrap.appendChild(list);
    const curEl = list.querySelector(".dp-cur");
    if (curEl) list.scrollTop = curEl.offsetTop - list.clientHeight / 2 + curEl.offsetHeight / 2;
  }

  function place() {
    if (!inst.open) return;
    const r = field.getBoundingClientRect();
    const w = pop.offsetWidth || 238;
    const h = pop.offsetHeight || 241;
    const vw = document.documentElement.clientWidth || window.innerWidth;
    const vh = window.innerHeight;
    let top = r.bottom + 4;
    if (top + h > vh - 8 && r.top - 4 - h >= 8) top = r.top - 4 - h;      // flip above
    let left = r.left;
    if (left + w > vw - 8) left = Math.max(8, vw - 8 - w);
    pop.style.top = `${Math.round(top)}px`;
    pop.style.left = `${Math.round(left)}px`;
  }

  function openCal(focusDay) {
    if (cfg.locked || inst.open) return;
    finishAll();
    const a = anchorISO();
    const p = parseISO(a);
    setView(p.y, p.m);
    inst.focusISO = a;
    inst.open = true;
    inst.list = null;
    pop.hidden = false;
    calBtn.setAttribute("aria-expanded", "true");
    renderCalendar();
    if (focusDay !== false) focusDayCell(a);
  }

  function closeCal(returnFocus) {
    if (!inst.open) return;
    inst.open = false;
    inst.list = null;
    pop.hidden = true;
    calBtn.setAttribute("aria-expanded", "false");
    if (returnFocus) calBtn.focus();
  }

  function focusDayCell(iso) {
    const b = pop.querySelector(`[data-iso="${iso}"]:not([disabled])`);
    if (b) { pop.querySelectorAll('.dp-day[tabindex="0"]').forEach((n) => n.setAttribute("tabindex", "-1")); b.setAttribute("tabindex", "0"); b.focus(); }
  }

  function moveFocus(iso) {
    const t = clampISO(iso, cfg.min, cfg.max);
    inst.focusISO = t;
    const p = parseISO(t);
    if (p.y !== inst.view.y || p.m !== inst.view.m) { setView(p.y, p.m); renderCalendar(); }
    focusDayCell(t);
  }

  function pick(iso) {
    const p = parseISO(iso);
    if (!p || iso < cfg.min || iso > cfg.max) return;
    setSegsFromISO(iso);
    inst.selected = iso;
    inst.invalid = false;
    renderSegs();
    schedule(iso, true);
    closeCal(true);
  }

  function finishAll() { for (const k of ORDER) finishSeg(k); afterChangeNoCal(); }
  function afterChangeNoCal() { const v = evaluate(); renderSegs(); schedule(v, false); }

  /* ---------- events ---------- */
  function on(target, type, fn, opts) {
    target.addEventListener(type, fn, opts);
    return () => target.removeEventListener(type, fn, opts);
  }
  const offs = [];

  // segments
  for (const k of ORDER) {
    const s = segEls[k];
    offs.push(on(s, "keydown", (e) => {
      if (cfg.locked || e.isComposing) return;
      if (e.ctrlKey || e.metaKey || e.altKey) {
        if (e.altKey && e.key === "ArrowDown") { e.preventDefault(); openCal(); }
        return;
      }
      if (/^[0-9]$/.test(e.key)) { e.preventDefault(); typeDigit(k, e.key); return; }
      switch (e.key) {
        case "Backspace": case "Delete": e.preventDefault(); backspace(k); break;
        case "ArrowUp": e.preventDefault(); stepSeg(k, 1); break;
        case "ArrowDown": e.preventDefault(); stepSeg(k, -1); break;
        case "ArrowLeft": { e.preventDefault(); const p = prevSeg(k); if (p) focusSeg(p); break; }
        case "ArrowRight": case "/": case "-": case ".": { e.preventDefault(); const n = nextSeg(k); if (n) { finishSeg(k); afterChange(); focusSeg(n); } break; }
        case "Home": e.preventDefault(); focusSeg("y"); break;
        case "End": e.preventDefault(); focusSeg("d"); break;
        case "Enter": e.preventDefault(); finishSeg(k); afterChange(true); break;
        case "Escape": break;
        case "Tab": case "Shift": case "Control": case "Alt": case "Meta": break;
        default: if (e.key && e.key.length === 1) e.preventDefault();
      }
    }));
    // Mobile keyboards often skip keydown details; handle the input event instead.
    offs.push(on(s, "beforeinput", (e) => {
      if (cfg.locked) { e.preventDefault(); return; }
      const t = e.inputType;
      if (t === "insertText" || t === "insertCompositionText") {
        e.preventDefault();
        for (const ch of String(e.data || "")) if (/^[0-9]$/.test(ch)) typeDigit(k, ch);
      } else if (t === "deleteContentBackward" || t === "deleteContentForward" || t === "deleteByCut") {
        e.preventDefault(); backspace(k);
      } else if (t !== "insertFromPaste") {
        e.preventDefault();
      }
    }));
    offs.push(on(s, "paste", (e) => {
      e.preventDefault();
      if (cfg.locked) return;
      const text = (e.clipboardData && e.clipboardData.getData("text")) || "";
      const hit = /(\d{4})\D?(\d{1,2})\D?(\d{1,2})/.exec(text.trim());
      if (!hit) return;
      const iso = toISO(+hit[1], +hit[2], +hit[3]);
      if (!parseISO(iso)) return;
      setSegsFromISO(iso);
      afterChange(true);
    }));
    offs.push(on(s, "focus", () => {
      // Select nothing visually; the highlight comes from :focus. Fresh typing starts a new buffer.
      inst.typing[k] = false;
    }));
    offs.push(on(s, "drop", (e) => e.preventDefault()));
    // A deliberate click starts a fresh entry instead of continuing a half-typed one.
    offs.push(on(s, "pointerdown", () => { inst.typing[k] = false; }));
  }

  // leaving the whole field -> finish partial text and commit
  offs.push(on(root, "focusout", (e) => {
    const to = e.relatedTarget;
    if (to && root.contains(to)) {
      // moving between segments: finish the one we left
      const k = e.target && e.target.getAttribute && e.target.getAttribute("data-k");
      if (k) { finishSeg(k); const v = evaluate(); renderSegs(); schedule(v, false); }
      return;
    }
    if (field.contains(e.target)) {
      for (const k of ORDER) finishSeg(k);
      const v = evaluate();
      renderSegs();
      if (inst.commitTimer) { clearTimeout(inst.commitTimer); inst.commitTimer = null; }
      emit(v);
    }
  }));

  // click on empty field area focuses a segment
  offs.push(on(field, "mousedown", (e) => {
    if (cfg.locked) return;
    if (e.target === field || e.target === segs) {
      e.preventDefault();
      const last = ORDER.find((k) => inst.v[k] === "") || "y";
      focusSeg(last === "y" && inst.v.y ? "d" : last);
    }
  }));

  offs.push(on(calBtn, "click", () => { if (inst.open) closeCal(true); else openCal(); }));
  offs.push(on(calBtn, "mousedown", (e) => { if (cfg.locked) e.preventDefault(); }));

  // popover
  offs.push(on(pop, "click", (e) => {
    const t = e.target.closest && e.target.closest("button, .dp-opt");
    if (!t || !pop.contains(t)) return;
    if (t.classList.contains("dp-day")) { if (!t.disabled) pick(t.getAttribute("data-iso")); return; }
    if (t.classList.contains("dp-opt")) {
      if (t.getAttribute("aria-disabled") === "true") return;
      const val = +t.getAttribute("data-v");
      if (inst.list === "month") setView(inst.view.y, val); else setView(val, inst.view.m);
      const was = inst.list;
      inst.list = null;
      inst.focusISO = null;
      renderCalendar();
      const b = pop.querySelector(`.dp-sel[data-act="${was}"]`);
      if (b) b.focus();
      return;
    }
    const act = t.getAttribute("data-act");
    if (act === "prev" || act === "next") {
      const idx = inst.view.y * 12 + (inst.view.m - 1) + (act === "next" ? 1 : -1);
      setView(Math.floor(idx / 12), (idx % 12) + 1);
      inst.list = null;
      inst.focusISO = null;
      renderCalendar();
      const nb = pop.querySelector(`.dp-nav[data-act="${act}"]`);
      if (nb && !nb.disabled) nb.focus();
    } else if (act === "month" || act === "year") {
      inst.list = inst.list === act ? null : act;
      renderCalendar();
      if (inst.list) { const c = pop.querySelector(".dp-list .dp-cur"); if (c) c.focus(); }
    }
  }));

  offs.push(on(pop, "keydown", (e) => {
    const t = e.target;
    if (e.key === "Escape") {
      e.preventDefault(); e.stopPropagation();
      if (inst.list) { const was = inst.list; inst.list = null; renderCalendar(); const b = pop.querySelector(`.dp-sel[data-act="${was}"]`); if (b) b.focus(); }
      else closeCal(true);
      return;
    }
    if (t.classList && t.classList.contains("dp-day")) {
      const iso = t.getAttribute("data-iso");
      let n = null;
      switch (e.key) {
        case "ArrowLeft": n = addDays(iso, -1); break;
        case "ArrowRight": n = addDays(iso, 1); break;
        case "ArrowUp": n = addDays(iso, -7); break;
        case "ArrowDown": n = addDays(iso, 7); break;
        case "PageUp": n = e.shiftKey ? addMonths(iso, -12) : addMonths(iso, -1); break;
        case "PageDown": n = e.shiftKey ? addMonths(iso, 12) : addMonths(iso, 1); break;
        case "Home": n = addDays(iso, -dow(iso)); break;
        case "End": n = addDays(iso, 6 - dow(iso)); break;
        case "Enter": case " ": e.preventDefault(); if (!t.disabled) pick(iso); return;
        default: return;
      }
      e.preventDefault();
      moveFocus(n);
      return;
    }
    if (t.classList && t.classList.contains("dp-opt")) {
      const opts = [...t.parentElement.querySelectorAll(".dp-opt:not([aria-disabled='true'])")];
      const i = opts.indexOf(t);
      let n = null;
      if (e.key === "ArrowDown") n = opts[Math.min(opts.length - 1, i + 1)];
      else if (e.key === "ArrowUp") n = opts[Math.max(0, i - 1)];
      else if (e.key === "Home") n = opts[0];
      else if (e.key === "End") n = opts[opts.length - 1];
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); t.click(); return; }
      if (n) { e.preventDefault(); n.focus(); n.scrollIntoView({ block: "nearest" }); }
    }
  }));

  // document-level: outside click, reposition
  const onDocDown = (e) => {
    if (!inst.open) return;
    const path = e.composedPath ? e.composedPath() : [];
    if (path.includes(root)) {
      if (inst.list && !path.some((n) => n.classList && (n.classList.contains("dp-list") || n.classList.contains("dp-sel")))) {
        inst.list = null; renderCalendar();
      }
      return;
    }
    closeCal(false);
  };
  const onReflow = () => place();
  inst.docCleanups.push(on(document, "pointerdown", onDocDown, true));
  inst.docCleanups.push(on(window, "resize", onReflow));
  inst.docCleanups.push(on(window, "scroll", onReflow, true));

  /* ---------- lifecycle ---------- */
  inst.cancelDestroy = () => { if (inst.destroyTimer) { clearTimeout(inst.destroyTimer); inst.destroyTimer = null; } };
  inst.scheduleDestroy = () => {
    inst.cancelDestroy();
    inst.destroyTimer = setTimeout(() => inst.destroy(), DESTROY_GRACE_MS);
  };
  inst.destroy = () => {
    if (inst.destroyed) return;
    inst.destroyed = true;
    inst.cancelDestroy();
    if (inst.commitTimer) clearTimeout(inst.commitTimer);
    offs.forEach((f) => f());
    inst.docCleanups.forEach((f) => f());
    root.remove();
  };
  inst.api = { typeDigit, backspace, stepSeg, openCal, closeCal, pick, flush, state: inst };

  /* ---------- initial paint ---------- */
  if (cfg.initial) { setSegsFromISO(cfg.initial); inst.selected = cfg.initial; inst.lastEmitted = cfg.initial; }
  else inst.lastEmitted = null;
  renderSegs();
  return inst;
}

/* ------------------------------------------------------------------------ entry point */

export default function (component) {
  const { data, parentElement: host, setStateValue } = component;
  const cfg = normalizeConfig(data);
  let inst = host.__dp;
  if (inst && !inst.destroyed && inst.cfg.key === cfg.key && inst.root.isConnected) {
    inst.setStateValue = setStateValue;     // keep the user's in-progress state; refresh the callback
    inst.cancelDestroy();
  } else {
    if (inst) inst.destroy();
    inst = createInstance(host, cfg, setStateValue);
    host.__dp = inst;
  }
  const mine = inst;
  return () => mine.scheduleDestroy();
}

export const __test = { dow, parseISO, toISO, daysIn, isLeap, weekday, addDays, addMonths, clampISO, normalizeConfig, createInstance, pad };
"""


@dataclass(frozen=True)
class DateBounds:
    """Selectable date window for one ticker."""

    ticker: str
    min_date: date
    max_date: date
    from_registry: bool = True  # False when fallback bounds were used


def _to_date(value: Any) -> date | None:
    """Parse a registry date cell (str / Timestamp / date / NaN) into a date, or None."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def compute_date_bounds(
    ticker: str,
    row: Mapping[str, Any] | pd.Series | None,
    today: date | None = None,
) -> DateBounds:
    """Return the selectable date window for `ticker` from its registry `row`.

    - min = registry startDate, max = registry endDate (never later than today).
    - A missing/corrupt date, or start > end, falls back to FALLBACK_MIN_DATE / today
      and sets ``from_registry=False``.
    """
    today = today or date.today()
    start = _to_date(row.get("startDate")) if row is not None else None
    end = _to_date(row.get("endDate")) if row is not None else None

    complete = start is not None and end is not None
    end = min(end, today) if end is not None else today
    start = start if start is not None else FALLBACK_MIN_DATE

    if start > end:  # corrupt / future-dated metadata -> don't lock the user out
        return DateBounds(ticker, FALLBACK_MIN_DATE, today, from_registry=False)
    return DateBounds(ticker, start, end, from_registry=complete)


def validate_date_range(
    bounds: DateBounds | None,
    start: date | None,
    end: date | None,
) -> tuple[str, str] | None:
    """Backend guard run before a request is sent. Returns ``(title, message)`` or None if OK.

    Rules: both dates present; both inside the ticker's data coverage; and the start
    date is the same day as, or earlier than, the end date.
    """
    if start is None or end is None:
        return "Invalid Date Range", "Please pick a start and end date."
    if bounds is not None and not (
        bounds.min_date <= start <= bounds.max_date
        and bounds.min_date <= end <= bounds.max_date
    ):
        return (
            "Date Out of Range",
            f"{bounds.ticker} has data from {bounds.min_date.isoformat()} "
            f"to {bounds.max_date.isoformat()}. Choose dates inside that range.",
        )
    if start > end:
        return "Invalid Date Range", "Start date must be the same as or earlier than the end date."
    return None


# ----------------------------------------------------------------------------------------
# Component plumbing
# ----------------------------------------------------------------------------------------
_component: Any = None


def _noop() -> None:
    """Callback required by components v2 to declare the ``value`` state key."""


def _get_component() -> Any:
    """Register the picker component once and return its mount callable."""
    global _component
    if _component is None:
        _component = st.components.v2.component(
            _COMPONENT_NAME,
            css=_PICKER_CSS,
            js=_PICKER_JS,
        )
    return _component


def _safe_key(*parts: str) -> str:
    """Join key parts for a component. Components v2 forbid ``__`` inside a key (it is their
    internal delimiter), so any run of underscores that long is collapsed to a single one."""
    return re.sub(r"_{2,}", "_", "-".join(parts))


def _parse_iso(raw: Any) -> date | None:
    """Parse the component's ``YYYY-MM-DD`` string; anything else (None, '', junk) -> None."""
    if not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def _stored_value(widget_key: str, fallback: date) -> str | None:
    """Value the widget currently holds in session state, or `fallback` for a brand-new widget.

    Lets a re-mounted front-end instance start from what the user already chose instead of
    snapping back to the default.
    """
    try:
        state = st.session_state[widget_key]
    except Exception:  # noqa: BLE001 - key absent (first run) or state unreadable
        return fallback.isoformat()
    try:
        raw = state["value"]
    except Exception:  # noqa: BLE001
        return fallback.isoformat()
    parsed = _parse_iso(raw)
    return parsed.isoformat() if parsed else None


def _picker(label: str, key: str, bounds: DateBounds | None, default: str) -> date | None:
    """Render one date picker; locked and empty when there is no valid ticker."""
    mount = _get_component()

    if bounds is None:
        mount(
            key=_safe_key(key, "locked"),
            data={"label": label, "locked": True, "upper": UPPERCASE_PLACEHOLDER},
            default={"value": None},
            on_value_change=_noop,
        )
        return None

    chosen_default = bounds.min_date if default == "min" else bounds.max_date
    # The ticker and range are part of the widget key, so switching ticker always
    # builds a fresh widget at the new default and can never hold an out-of-range date.
    widget_key = _safe_key(key, bounds.ticker, bounds.min_date.isoformat(), bounds.max_date.isoformat())
    result = mount(
        key=widget_key,
        data={
            "label": label,
            "locked": False,
            "upper": UPPERCASE_PLACEHOLDER,
            "min": bounds.min_date.isoformat(),
            "max": bounds.max_date.isoformat(),
            "initial": _stored_value(widget_key, chosen_default),
        },
        default={"value": chosen_default.isoformat()},
        on_value_change=_noop,
    )
    try:
        raw = result["value"]
    except Exception:  # noqa: BLE001 - defensive: never break the page on a component hiccup
        raw = None
    return _parse_iso(raw)


def start_date_input(bounds: DateBounds | None, key: str = "start_date_input") -> date | None:
    """Start-date picker: earliest selectable day is the ticker's first data day (pre-selected)."""
    return _picker("Start Date", key, bounds, default="min")


def end_date_input(bounds: DateBounds | None, key: str = "end_date_input") -> date | None:
    """End-date picker: latest selectable day is the ticker's last data day (pre-selected)."""
    return _picker("End Date", key, bounds, default="max")
