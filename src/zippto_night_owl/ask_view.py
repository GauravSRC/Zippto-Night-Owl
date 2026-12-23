"""Explicit submission and session-local history for the analytical assistant."""

import hashlib
from collections import deque

import duckdb
import pandas as pd
import streamlit as st

from .assistant import dispatch
from .routing import LIMIT, RoutingError, check_text, reserve, route, settings

EXAMPLES = {
    "Q6 · Night and day margin": dict(intent="official", question=6),
    "Mumbai night orders": dict(intent="overview", city="Mumbai", band="Night", metric="orders"),
    "Rank cities by net GMV": dict(intent="ranking", metric="net_gmv"),
    "Compare night and day AOV": dict(intent="comparison", metric="aov"),
    "Weekly night orders": dict(intent="weekly", band="Night"),
    "Effect of free delivery": dict(intent="experiment"),
    "Did the effect fade?": dict(intent="novelty"),
    "Daytime spillover": dict(intent="spillover"),
    "Forecast night orders": dict(intent="forecast"),
    "Audit raw records": dict(intent="audit"),
}


def credentials():
    key, model = settings()
    try:
        secrets = {name: st.secrets.get(name) for name in ("GEMINI_API_KEY", "GEMINI_MODEL")}
    except (FileNotFoundError, ValueError):
        return key, model
    return settings(secrets)


def ask_page(root, identity):
    st.subheader("Ask the data")
    st.caption(
        "Restate the metric and scope each time. History is for display only. Overview filters do not carry over. Official answers and published inference keep their original populations."
    )
    if not (root / "reports/forecast.json").exists():
        st.info("Run the full phase2 analysis to enable all queries.")
        return
    key, model = credentials()
    history = st.session_state.setdefault("answers_history", [])
    if st.session_state.get("chat_snapshot") != identity:
        history.clear()
        st.session_state.chat_snapshot = identity
    if key:
        st.caption(
            "Gemini routes the submitted question only. Calculations run locally. Never include personal details or credentials. Free-tier requests may be used to improve Google products."
        )
    else:
        st.info("Gemini is not configured here. Verified local queries are available below.")
    with st.form("ask_form", clear_on_submit=True):
        question = st.text_input(
            "Question",
            placeholder="How many night orders were delivered in Mumbai?",
            max_chars=LIMIT,
        )
        submitted = st.form_submit_button("Ask Gemini", type="primary", disabled=not key)
    st.caption(
        "Try “Compare night and day AOV” or “Show official Q8”. Filter by city, band, assignment or two ISO dates. Weekly trends cover orders only. Exact hours and individual records are unavailable."
    )
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    example = left.selectbox("Verified local queries · no Gemini call", list(EXAMPLES))
    direct = right.button("Run locally", width="stretch")
    if history and st.button("Clear conversation"):
        history.clear()
        st.rerun()
    if submitted or direct:
        try:
            text = example if direct else question.strip()
            digest = hashlib.sha256(repr(("v1", identity, model, text)).encode()).hexdigest()
            if direct:
                request = EXAMPLES[example]
                label = "Verified local query"
                digest = None
            else:
                check_text(text)
                previous = next((h for h in history if h[0] == digest), None)
                if previous:
                    request = previous[2]
                    label = "Cached Gemini route · " + model
                else:
                    reserve(st.session_state.setdefault("ask_limit", deque()))
                    with st.spinner("Resolving the question…"):
                        request = route(text, key, model)
                    label = "Gemini route · " + model
            answer = dispatch(root, request)
            history.insert(0, (digest, text, request, label, answer))
            del history[6:]
        except RoutingError as exc:
            st.warning(str(exc))
        except (KeyError, OSError, ValueError, duckdb.Error):
            st.warning(
                "This result is unavailable in the current snapshot. Try a different example."
            )
    for _, text, request, label, answer in history:
        with st.chat_message("user"):
            st.text(text)
        with st.chat_message("assistant"):
            st.caption(label + " · " + answer.kind)
            st.write(answer.summary)
            st.caption(answer.scope)
            if answer.rows:
                st.dataframe(pd.DataFrame(answer.rows), hide_index=True)
            st.write(answer.definition)
            st.caption(answer.snapshot)
            with st.expander("Evidence and parameters"):
                st.json(request)
                st.code(
                    answer.evidence,
                    language="sql" if "select " in answer.evidence.lower() else None,
                )
                st.link_button("Open source or method", answer.source)
