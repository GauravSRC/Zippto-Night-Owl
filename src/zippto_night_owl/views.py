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


def forecast_page(reports):
    from .delivery import forecast_figure

    st.subheader("Forecast as of 22 November 2026")
    st.caption(
        "Delivered night orders · 23 Nov – 20 Dec 2026 · Assumes the observed policy mix and enabled stores continue"
    )
    if read_json(reports / "manifest.json")["analysis"] != "phase2":
        st.info("Run python -m zippto_night_owl phase2 to build the forecasts.")
        return
    meta = read_json(reports / "forecast.json")
    total = pd.read_csv(reports / "forecast_total.csv").set_index("city")
    city = st.selectbox(
        "Forecast area",
        ["All cities", *sorted(total.index.drop("All cities"))],
        key="forecast_city",
    )
    row = total.loc[city]
    a, b, c = st.columns(3)
    a.metric("Expected orders · 28 days", f"{row.expected:,.1f}", border=True)
    for col, level in ((b, 80), (c, 95)):
        col.metric(
            f"{level}% prediction interval",
            f"{row[f'low{level}']:,.0f} – {row[f'high{level}']:,.0f}",
            border=True,
        )
    st.plotly_chart(forecast_figure(reports, city), config={"displayModeBar": False})
    st.caption(
        "Expected counts retain fractions. Each range comes from summing simulated counts within each path before taking quantiles."
    )
    period = st.radio("View forecast", ["Weekly", "Daily"], horizontal=True)
    data = pd.read_csv(reports / f"forecast_{period.lower()}.csv")
    st.dataframe(data.loc[data.city == city].round({"expected": 1}), hide_index=True)
    st.markdown("#### Four-week validation")
    st.write(
        f"Selected **{meta['winner'].replace('_', ' ')}** on two seven-day checks through 25 October, using the lowest mean absolute error across city-days. Refit on 56 days for delivery."
    )
    st.caption(
        "Train 28 Sep – 25 Oct · Test 26 Oct – 22 Nov · One 28-day forecast per model. All cities pools city-days. WAPE divides absolute error by actual orders. Runtime covers point estimation."
    )
    metrics = pd.read_csv(reports / "forecast_metrics.csv")
    scope = "Pooled city-days" if city == "All cities" else city
    table = metrics.loc[(metrics.stage == "holdout") & (metrics.scope == scope)]
    st.dataframe(
        table[["model", "mae", "wape", "runtime_ms"]].rename(
            columns={"mae": "MAE · orders", "wape": "WAPE %", "runtime_ms": "Time · ms"}
        ),
        hide_index=True,
        height="content",
    )
    selected = table.loc[table.model == meta["winner"]].iloc[0]
    st.warning(
        f"Observed coverage across {selected.observations} city-days was {selected.coverage_80:.1%} for the 80% interval and {selected.coverage_95:.1%} for the 95% interval. Only two weeks of development errors and one correlated holdout inform this check."
    )
    st.caption(
        f"{meta['draws']:,} simulated paths · {meta['interval_method']}. The forecast excludes changes in policy and capacity. Holiday demand could differ."
    )
    with st.container(horizontal=True):
        for name in (
            "forecast.md",
            "forecast_daily.csv",
            "forecast_weekly.csv",
            "forecast_total.csv",
            "forecast_metrics.csv",
            "forecast_backtest.csv",
            "daily_demand.csv",
        ):
            st.download_button(name, (reports / name).read_bytes(), name, on_click="ignore")
