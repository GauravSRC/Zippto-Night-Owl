"""Streamlit presentation for the prepared assignment and weekly results."""

import pandas as pd
import streamlit as st

from .longitudinal import weekly_figure
from .review import read_json


def show_effects(rows):
    labels = {
        "converted": "Night conversion (pp difference)",
        "orders": "Total orders",
        "night_aov": "Gross night AOV (INR)",
    }
    values = []
    for r in rows:
        row = {
            "Measure": labels.get(r["metric"], r["metric"].replace("_", " ").capitalize()),
            "Free delivery": f"{r['free_delivery_estimate']:,.5f}",
            "Control": f"{r['control_estimate']:,.5f}",
            "Difference": f"{r['difference']:+,.5f}",
            "95% interval": f"{r['low']:+.5f} to {r['high']:+.5f}",
            "Raw p": f"{r['p']:.3g}",
        }
        if "holm_p" in r:
            row["Holm p"] = f"{r['holm_p']:.3g}"
        values.append(row)
    st.dataframe(pd.DataFrame(values), hide_index=True, height="content")


def experiment_page(reports):
    st.subheader("Free night delivery")
    st.caption(
        "28 Sep – 22 Nov 2026 · All assigned customers · Overview filters do not change inference"
    )
    if read_json(reports / "manifest.json")["analysis"] != "phase2":
        st.info("Run python -m zippto_night_owl phase2 to build the experiment reports.")
        return
    checks = read_json(reports / "assignment_checks.json")
    effects = read_json(reports / "effects.json")
    st.write(
        "Both arms could shop at night. Assignment changed the fee. The launch itself was not randomized."
    )
    a, b, c = st.columns(3)
    a.metric("Night orders per user · lift", f"{effects[0]['lift_pct']:+.2f}%", border=True)
    b.metric("Variable INR / user · change", f"{effects[1]['difference']:+.2f}", border=True)
    c.metric("Night fee exceptions", checks["night_fee_exceptions"], border=True)
    st.markdown("#### Assignment effects")
    st.caption(
        f"Free delivery n = {checks['observed']['free_delivery']:,} · Control n = {checks['observed']['control']:,}. Night frequency lift 95% bootstrap interval {effects[0]['lift_low']:.2f}% to {effects[0]['lift_high']:.2f}%."
    )
    show_effects(effects)
    st.caption(
        "Counts and variable INR per assigned user. Conversion estimates are proportions with differences in percentage points. AOV divides gross INR by orders. Holm adjusts the first four tests. Full-cash sensitivity is exploratory."
    )
    st.warning(
        "Buyer composition can affect AOV. Fixed store costs are shared, so the experimental comparison uses variable contribution."
    )
    with st.expander("Randomization, baseline balance and delivery fees"):
        st.write(
            f"Assigned {checks['assigned_at']}. 50:50 Pearson check against {checks['expected_each']:,.0f} per arm, p = {checks['srm_p']:.4f}. Flag below 0.01. {checks['balance_warnings']} standardized differences reached ±0.10."
        )
        st.dataframe(pd.read_csv(reports / "balance.csv"), hide_index=True)
        st.dataframe(checks["fee_distribution"], hide_index=True)
        st.caption(
            "Prelaunch measures cover eight weeks. Small imbalances alone cannot establish correct randomization."
        )
    st.markdown("#### Did the effect persist?")
    metric = st.radio(
        "Weekly comparison",
        ["night_orders", "night_variable_contribution"],
        format_func=lambda m: m.replace("_", " ").title(),
        horizontal=True,
    )
    st.plotly_chart(weekly_figure(read_json(reports / "weekly.json"), metric))
    st.caption(
        "Exploratory changes per user per week. Each person's weeks 3–8 average minus weeks 1–2 average, then treatment minus control."
    )
    show_effects(read_json(reports / "novelty.json"))
    st.markdown("#### Daytime spillover and combined economics")
    show_effects(read_json(reports / "spillover.json"))
    st.caption(
        "Exploratory eight-week effects with unadjusted intervals. Shared capacity can change under full rollout."
    )
    with st.expander("Night buyers versus others · descriptive only"):
        st.dataframe(pd.read_csv(reports / "association.csv"), hide_index=True)
        st.caption(
            "Converted = 1 means at least one night purchase. Selection on buying behavior can reflect prior habits. These associations cannot establish causality."
        )
    st.markdown("#### Evidence downloads")
    with st.container(horizontal=True):
        for name in (
            "experiment.md",
            "effects.csv",
            "balance.csv",
            "weekly.csv",
            "novelty.csv",
            "spillover.md",
            "spillover.csv",
        ):
            st.download_button(name, (reports / name).read_bytes(), name, on_click="ignore")
