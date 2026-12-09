"""Streamlit ticker input widget with uppercase normalization and rich top-5 dropdown."""

import pandas as pd
import streamlit as st


def match_tickers(
    query: str,
    tickers_df: pd.DataFrame | None,
    limit: int = 5,
) -> pd.DataFrame:
    """Return up to `limit` best-matching tickers with full registry metadata."""
    clean_query = (query or "").strip().upper()
    if (
        not clean_query
        or tickers_df is None
        or tickers_df.empty
        or "ticker" not in tickers_df.columns
    ):
        return pd.DataFrame(columns=["ticker"])

    tickers = tickers_df["ticker"].astype(str)
    match_mask = tickers.str.contains(clean_query, regex=False, na=False)
    candidates = tickers_df[match_mask].copy()
    if candidates.empty:
        return candidates

    cand_tickers = candidates["ticker"].astype(str)
    candidates["_exact"] = (cand_tickers == clean_query).astype(int)
    candidates["_prefix"] = cand_tickers.str.startswith(clean_query, na=False).astype(int)
    candidates["_len"] = cand_tickers.str.len()
    candidates["_end"] = (
        candidates["endDate"].fillna("").astype(str)
        if "endDate" in candidates.columns
        else ""
    )

    candidates = candidates.sort_values(
        by=["_exact", "_prefix", "_end", "_len", "ticker"],
        ascending=[False, False, False, True, True],
    )
    candidates = candidates.drop(columns=["_exact", "_prefix", "_len", "_end"])
    return candidates.drop_duplicates(subset=["ticker"]).head(limit).reset_index(drop=True)


def lookup_ticker(tickers_df: pd.DataFrame | None, ticker: str) -> pd.Series | None:
    """Return the registry row for `ticker` if it is an exact, valid symbol, else None.

    This is the single source of truth for "is this a valid ticker?". Matching is
    exact (case-insensitive, whitespace-trimmed); partial matches are NOT valid.
    If the registry lists the symbol more than once, the row with the latest
    endDate (then earliest startDate) wins, the same preference the dropdown uses.
    """
    clean = (ticker or "").strip().upper()
    if not clean or tickers_df is None or tickers_df.empty or "ticker" not in tickers_df.columns:
        return None

    rows = tickers_df[tickers_df["ticker"].astype(str).str.upper() == clean]
    if rows.empty:
        return None
    if len(rows) > 1:
        end = rows["endDate"].fillna("").astype(str) if "endDate" in rows.columns else ""
        start = rows["startDate"].fillna("9999").astype(str) if "startDate" in rows.columns else ""
        rows = rows.assign(_end=end, _start=start).sort_values(
            by=["_end", "_start"], ascending=[False, True]
        )
    return rows.iloc[0]


def _resolved_key(target_key: str) -> str:
    """Session-state key remembering which valid ticker the rest of the app last saw."""
    return f"{target_key}_resolved"


def _open_key(target_key: str) -> str:
    """Session-state key holding whether the suggestion dropdown is open."""
    return f"{target_key}_open"


def _on_user_edit(target_key: str) -> None:
    """Fires only when the user edits the box (typing, deleting, clearing).

    Opening is an explicit event, not something inferred by comparing strings,
    so seeded/programmatic values never open the dropdown.
    """
    st.session_state[_open_key(target_key)] = True


def _select_ticker(target_key: str, ticker: str) -> None:
    """Callback for a clicked suggestion: fill the box and close the dropdown.

    Closing is unconditional. It does NOT depend on whether the chosen ticker
    equals what was typed, or is a prefix of other tickers (GLD vs GLDB/GLDM).
    """
    st.session_state[target_key] = ticker
    st.session_state[_open_key(target_key)] = False


def _format_suggestion_label(row: pd.Series) -> str:
    """Format a single ticker row with symbol, exchange, assetType, currency, and date span."""
    symbol = str(row.get("ticker", "")).strip()
    exchange = str(row.get("exchange", "")).strip() if pd.notna(row.get("exchange")) else "—"
    asset_type = str(row.get("assetType", "")).strip() if pd.notna(row.get("assetType")) else "—"
    currency = (
        str(row.get("priceCurrency", "")).strip()
        if pd.notna(row.get("priceCurrency"))
        else "—"
    )
    start_dt = str(row.get("startDate", "")).strip() if pd.notna(row.get("startDate")) else "—"
    end_dt = str(row.get("endDate", "")).strip() if pd.notna(row.get("endDate")) else "—"

    return (
        f"**{symbol}** · {exchange} · `{asset_type}` · {currency}  \n"
        f":small[Coverage: `{start_dt}` → `{end_dt}`]"
    )


@st.fragment
def ticker_name_input(
    tickers_df: pd.DataFrame | None = None,
    key: str = "ticker_input",
) -> str:
    """Render an uppercase ticker input with live top-5 metadata dropdown beneath it.

    The box starts empty and the dropdown stays closed until the user types.
    """
    open_key = _open_key(key)
    if key not in st.session_state:
        st.session_state[key] = ""
    st.session_state.setdefault(open_key, False)

    raw_value = st.text_input(
        "Ticker",
        key=key,
        type="search",
        live="300ms",
        placeholder="Search ticker (e.g. GLD, AMZN)...",
        on_change=_on_user_edit,
        args=(key,),
    )
    clean_ticker = (raw_value or "").strip().upper()

    if st.session_state[open_key] and clean_ticker:
        matches = match_tickers(clean_ticker, tickers_df, limit=5)
        if not matches.empty:
            is_exact_only = len(matches) == 1 and matches.iloc[0]["ticker"] == clean_ticker
            if not is_exact_only:
                with st.container(key=f"{key}_dropdown"):
                    for idx, row in matches.iterrows():
                        symbol = str(row["ticker"])
                        st.button(
                            _format_suggestion_label(row),
                            icon=":material/show_chart:",
                            key=f"{key}_sug_{idx}_{symbol}",
                            width="stretch",
                            on_click=_select_ticker,
                            args=(key, symbol),
                        )

    # The rest of the app (date pickers, Compute) depends on whether the box holds a
    # valid ticker. This widget is a fragment, so tell the whole app to rerun, but
    # only when that validity / identity actually changes, not on every keystroke.
    if tickers_df is None:
        resolved = clean_ticker  # registry unavailable: cannot validate, pass text through
    else:
        row = lookup_ticker(tickers_df, clean_ticker)
        resolved = clean_ticker if row is not None else ""
    resolved_key = _resolved_key(key)
    if st.session_state.get(resolved_key, "") != resolved:
        st.session_state[resolved_key] = resolved
        st.rerun(scope="app")

    return clean_ticker
