"""Recorded synthetic study. This view makes no network requests."""

import streamlit as st

from .review import read_json


def study_panel(reports):
    file = reports / "assistant_evaluation.json"
    if not file.exists():
        return
    scores = read_json(file)

    def ratio(values):
        return "/".join(map(str, values)) if values[1] else "Unavailable"

    with st.expander("How reliable are the answers?"):
        st.write(
            f"Direct checks passed for {ratio(scores['analytical'])} labeled answer alternatives. These bypass question interpretation."
        )
        st.caption(
            "30 development questions and 30 separate evaluation questions. AI helped write the questions. Each task requires the intended result and evidence or the expected clarification or refusal."
        )
        for name, title in (
            ("evaluation_mock", "Injected routes"),
            ("evaluation_live", "Live Gemini"),
        ):
            if name not in scores:
                continue
            pair = scores[name]
            st.markdown(f"**{title} · first evaluation**")
            rows = []
            for key, metric in [
                ("success", "Tasks"),
                ("coverage", "Answered"),
                ("operation", "Operation and metric"),
                ("scope", "Scope"),
                ("numeric", "Numbers if understood"),
                ("false_refusal", "False refusals"),
                ("handling", "Appropriate declines"),
                ("evidence", "Evidence present"),
            ]:
                rows.append(
                    {
                        "Measure": metric,
                        "Original": ratio(pair["original"][key]),
                        "Candidate": ratio(pair["candidate"][key]),
                    }
                )
            st.table(rows)
            if name.endswith("live"):
                for label, d in pair.items():
                    timing = (
                        " / ".join(map(str, d["latency_ms"])) if d["latency_ms"] else "unavailable"
                    )
                    st.caption(
                        f"{label.title()} · {d['attempts']} fresh attempts · {d['cached']} cached · {len(d['unrun'])} unrun · {ratio(d['availability'])} usable responses among recorded calls · median / p95 {timing} ms (n = {d['latency_n']})"
                    )
        st.caption(
            "First-run scores include one lost original write and two candidate provider errors. A subsequent mock regression checked the restored ‘since launch’ phrase. Mocks probe validator mistakes. Live results include local screening. Neither study predicts accuracy on visitor questions. Check the scope and evidence before acting."
        )
        st.download_button(
            "Download routing scores", file.read_bytes(), file.name, "application/json"
        )
        st.markdown(
            "[Study design and failures](https://github.com/GauravSRC/Zippto-Night-Owl/blob/main/docs/ROUTING_STUDY.md)"
        )
