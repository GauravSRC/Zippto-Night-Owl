"""Aggregate exploratory uncertainty and baseline partitions."""

import pandas as pd
import streamlit as st

from .review import read_json


def robustness_panel(reports):
    file = reports / "robustness.json"
    if not file.exists():
        return
    info = read_json(file)
    with st.expander("Robustness and baseline groups"):
        st.write(
            f"Exploratory · {info['assigned']:,} assigned users, including {info['nonbuyers']:,} post-launch nonbuyers. All effects are free night delivery minus control per assigned user."
        )
        cor = info["correlations"]
        st.caption(
            f"Prelaunch activity correlates {cor['total_variable_contribution']:.3f} with all-hours variable INR, {cor['night_orders']:.3f} with night counts and {cor['night_variable_contribution']:.3f} with night variable INR."
        )
        labels = {
            "total_variable_contribution": "Total variable INR",
            "night_orders": "Night orders",
        }
        estimates = []
        for d in info["adjustments"]:
            for label in ("raw", "adjusted"):
                estimates.append(dict(outcome=labels[d["metric"]], method=label, **d[label]))
        st.dataframe(pd.DataFrame(estimates).round(5), hide_index=True)
        st.caption(
            "Marginal 95% intervals. Adjustment uses centered prelaunch orders and city with treatment interactions and HC3 standard errors. Shared-store interference can remain. Variable INR excludes shared fixed expenses."
        )
        source = reports / "segments.csv"
        data = pd.read_csv(source)
        partition = st.radio(
            "Baseline groups",
            ["city", "pre_orders"],
            format_func=lambda x: "City" if x == "city" else "Prelaunch orders",
            horizontal=True,
        )
        metric = st.selectbox("Subgroup outcome", list(labels), format_func=labels.get)
        group = data[(data.partition == partition) & (data.metric == metric)].drop(
            columns=["partition", "metric"]
        )
        st.dataframe(group.round(4), hide_index=True)
        st.caption(
            "Nonbuyers have no post-launch orders. No night means no night purchases. Small flags identify arms below 500. Scroll across for marginal intervals or download all rows."
        )
        tests = pd.DataFrame(info["interactions"])
        tests["metric"] = tests.metric.map(labels)
        st.dataframe(tests.round(5), hide_index=True)
        st.write(
            f"Smallest Holm p = {tests.holm_p.min():.3f}. No convincing targeting case emerged from these groups."
        )
        st.caption(
            "Holm correction over four joint interaction tests. Differences in within-group significance alone cannot support targeting. A future policy needs prospective contribution and service tests."
        )
        st.download_button("Download baseline groups", source.read_bytes(), source.name, "text/csv")
        st.download_button(
            "Download robust estimates", file.read_bytes(), file.name, "application/json"
        )
