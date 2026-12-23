"""Render published financial projections without re-estimating margins."""

import pandas as pd
import streamlit as st

from .review import read_json


def outlook_panel(reports, location):
    file = reports / "outlook.json"
    if not file.exists():
        return
    report = read_json(file)
    with st.expander("Four-week contribution and break-even"):
        st.write(
            f"Observed night operating contribution was INR {report['observed']:,.0f} over eight weeks. The projection covers 23 Nov – 20 Dec only. {report['stores']} stores × 28 nights = {report['store_nights']} store-nights, including nights with no orders."
        )
        summary = []
        for name, label in (("primary", "Primary"), ("cash", "Full cash")):
            d = report[name]
            summary.append(
                {
                    "Refunds": label,
                    "Variable INR": round(d["variable"]),
                    "Fixed INR": round(d["fixed"]),
                    "Operating INR": round(d["contribution"]),
                    "95% low": round(d["low95"]),
                    "95% high": round(d["high95"]),
                }
            )
        st.dataframe(summary, hide_index=True)
        cash = st.checkbox("Use full-cash refunds for details", key=f"outlook_{location}")
        d = report["cash" if cash else "primary"]
        st.caption(
            "28 Sep – 22 Nov city unit margins, policy and footprint held fixed. Primary applies goods margin after refunds. Full cash deducts the entire refund. Demand-only ranges use joint draws across all cities and dates."
        )
        st.write(
            f"{d['break_even_paths']:,} of {report['draws']:,} simulated paths reached break-even under these assumptions. Two weeks of historical errors give limited information. Profitability can still be possible outside these simulations."
        )
        frame = pd.DataFrame(d["cities"])[
            ["city", "orders", "unit", "variable", "fixed", "contribution", "threshold", "gap"]
        ]
        st.dataframe(frame.round(2), hide_index=True)
        st.caption(
            "Unit is variable INR per order. Threshold rounds required orders up. Gap uses the unrounded requirement less expected orders. Fixed costs remain payable even at zero orders."
        )
        target = d["pooled"]["threshold"]
        if target is not None and d["fee_gap"] is not None:
            st.write(
                f"At the historical sales mix the pooled break-even is {target:,.0f} orders. At the forecast city mix and volume the shortfall is INR {d['fee_gap']:,.2f} per order."
            )
        grid = pd.DataFrame(d["grid"]).pivot(
            index="volume_pct", columns="extra_fee", values="operating"
        )
        grid.columns = [f"+INR {n}" for n in grid.columns]
        grid.index = [f"{n}% volume" for n in grid.index]
        st.markdown("**Hypothetical operating INR by additional fee and forecast volume**")
        st.dataframe(grid.round().astype(int))
        st.caption(
            "Charge the extra fee once per delivery. Volume changes independently. This grid estimates neither elasticity nor demand redistribution. The historical scenario controls do not modify this projection."
        )
        for name in ("outlook.json", "future_calendar.csv", "joint_paths.json"):
            st.download_button(
                f"Download {name}", (reports / name).read_bytes(), name, key=f"{location}_{name}"
            )
