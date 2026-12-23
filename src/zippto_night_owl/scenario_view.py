"""Night economics with editable operating assumptions."""

import pandas as pd
import streamlit as st

from .scenarios import compare, inputs, pool, project


@st.cache_data(show_spinner=False)
def snapshot(root, identity):
    return inputs(root)


def reset():
    for key in (
        "sim_city",
        "sim_store",
        "sim_cash",
        "sim_volume",
        "sim_fee",
        "sim_rider",
        "sim_fixed",
    ):
        st.session_state.pop(key, None)
    st.toast("Scenario reset to observed prices and demand", icon=":material/restart_alt:")


def fmt(x):
    return "Unavailable" if x is None else f"{x:,.2f}"


def scenario_page(root, identity):
    st.subheader("Night break-even")
    st.caption(
        "28 Sep – 22 Nov 2026 · 00:00–04:00 IST · Both arms · Fixed operating footprint. These are hypothetical changes, independent of Overview filters."
    )
    with st.skeleton(height=90):
        rows = snapshot(root, identity)
    a, b, c = st.columns([2, 2, 1], vertical_alignment="bottom")
    city = a.selectbox(
        "Scenario city", ["All cities", *sorted({r["city"] for r in rows})], key="sim_city"
    )
    stores = [
        "All stores",
        *[r["store_id"] for r in rows if city == "All cities" or city == r["city"]],
    ]
    if st.session_state.get("sim_store") not in stores:
        st.session_state.sim_store = "All stores"
    store = b.selectbox("Enabled store", stores, key="sim_store")
    c.button("Reset scenario", on_click=reset, width="stretch")
    cash = (
        st.radio("Refund accounting", ["Primary", "Full cash"], horizontal=True, key="sim_cash")
        == "Full cash"
    )
    st.caption(
        "Primary reduces the goods margin base by refunds. Full cash deducts every refunded rupee after goods margin."
    )
    default = project(pool(rows))["fixed_per_night"]
    with st.container(border=True):
        st.markdown("**What changes?**")
        left, right = st.columns(2)
        volume = left.slider("Demand multiplier", 0.0, 3.0, 1.0, 0.05, key="sim_volume")
        fee = right.slider("Additional INR collected per order", 0, 60, 0, key="sim_fee")
        rider = left.slider("Rider cost change per order · INR", -40, 60, 0, key="sim_rider")
        fixed = right.number_input(
            "Fixed INR per enabled store-night",
            min_value=0,
            value=int(default),
            step=100,
            key="sim_fixed",
        )
    a, s, detail = compare(
        rows, city, store, cash=cash, multiplier=volume, fee=fee, rider=rider, fixed=fixed
    )
    x, y, z = st.columns(3)
    x.metric("Observed contribution · INR", fmt(a["contribution"]), border=True)
    y.metric(
        "Scenario contribution · INR",
        fmt(s["contribution"]),
        delta=fmt(s["contribution"] - a["contribution"]),
        border=True,
    )
    z.metric("Required orders / store-night", fmt(s["required_rate"]), border=True)
    if s["target"] is None:
        st.warning(
            "Unit economics are unknown without observed deliveries."
            if s["unit"] is None
            else "No finite positive-volume break-even at this margin."
        )
    else:
        st.write(
            f"At this unit margin, cost coverage requires **{fmt(s['target'])} expected orders** across the footprint, or **{s['threshold']:,} whole orders**. A uniform nightly target rounds up to **{s['integer_rate']:,}** per store."
        )
        st.caption(
            f"Break-even volume relative to observed orders {s['volume_gap_pct']:+.1f}%. The uniform target is illustrative. Local margins vary."
        )
    labels = {
        "orders": "Orders",
        "store_nights": "Enabled store-nights",
        "orders_per_night": "Orders / store-night",
        "unit": "Variable INR / incremental order",
        "fixed": "Fixed INR",
        "variable": "Variable INR",
        "contribution": "Operating INR",
        "per_order": "Operating INR / order",
        "required_rate": "Required orders / store-night",
    }
    data = []
    for k, label in labels.items():
        delta = s[k] - a[k] if a[k] is not None and s[k] is not None else None
        data.append([label, fmt(a[k]), fmt(s[k]), fmt(delta)])
    st.dataframe(
        pd.DataFrame(data, columns=["Measure", "Baseline", "Scenario", "Change"]),
        hide_index=True,
        height="content",
    )
    st.markdown("#### City and store detail")
    st.caption(
        "Each level independently reconciles to the total. Required orders divide fixed costs by the local variable margin and enabled nights."
    )
    frame = pd.DataFrame(detail)
    for col in frame.columns[2:]:
        frame[col] = frame[col].map(lambda v: None if v is None else round(float(v), 2))
    st.dataframe(frame, hide_index=True)
    st.info(
        "The fee is an increment to collected revenue. Demand, cost and fee controls move independently. The offer experiment cannot identify elasticity, an optimal price or the effect of closing stores."
    )
