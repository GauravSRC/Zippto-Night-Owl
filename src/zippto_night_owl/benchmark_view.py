"""Read only small precomputed forecast tables in Streamlit."""

import pandas as pd
import streamlit as st


def model_panel(reports):
    result = reports / "forecast_comparison.csv"
    if not result.exists():
        return
    with st.expander("Forecast checks by horizon and city"):
        df = pd.read_csv(result)
        interval = reports / "interval_quality.csv"
        quality = pd.read_csv(interval)
        st.caption(
            "Retrospective comparison · delivered night orders only. Weekly origins share history. Targets overlap at 14 days. Just one 28-day origin. No actuals for the future four weeks."
        )
        left, right = st.columns(2)
        h = left.selectbox("Forecast days", [28, 14, 7])
        scope = right.selectbox(
            "Error population",
            [
                "Pooled city-days",
                "National daily",
                *sorted(set(df.scope) - {"Pooled city-days", "National daily"}),
            ],
        )
        rows = df[(df.horizon == h) & (df.scope == scope)]
        st.write(
            f"{int(rows.origins.iloc[0])} origins · {int(rows.n.iloc[0])} scored observations per model"
        )
        st.dataframe(
            rows[["model", "mae", "wape", "rmse", "bias", "mase"]]
            .rename(columns={"wape": "WAPE %"})
            .round(3),
            hide_index=True,
        )
        st.caption(
            "Errors in orders. Positive bias means too high. MASE scales each miss by training-only weekly changes. The original city-day choice loses to seasonal naïve on the combined daily total at 28 days."
        )
        st.markdown("**Original 28-day test intervals · weekday mean**")
        st.dataframe(
            quality[quality.scope == ("All cities" if scope == "National daily" else scope)]
            .drop(columns="scope")
            .round(2),
            hide_index=True,
        )
        st.caption(
            "Nominal and coverage in %. Width and interval score in orders. Lower scores reward narrow ranges and penalize misses. Calibration uses only two weeks of development errors."
        )
        for label, file in (
            ("Download forecast comparison", result),
            ("Download interval checks", interval),
        ):
            st.download_button(label, file.read_bytes(), file.name, "text/csv")
