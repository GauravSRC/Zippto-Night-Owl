"""Local Streamlit reader. Only the CLI and notebook build artifacts."""

import os
from decimal import Decimal
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

from zippto_night_owl.answers import display
from zippto_night_owl.review import (
    city_chart,
    complete,
    overview,
    read_json,
    verify_answers,
    weekly_chart,
)
from zippto_night_owl.storage import checksum

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
ROOT = Path(os.environ.get("ZIPPTO_ARTIFACTS", "artifacts")).resolve()
REPORTS = ROOT / "reports"


@st.cache_data(show_spinner=False)
def summaries(root, identity):
    reports = root / "reports"
    return (
        read_json(reports / "audit.json"),
        read_json(reports / "cleaning.json"),
        read_json(reports / "answers.json"),
        pd.read_csv(reports / "waterfall.csv"),
        sorted(pd.read_parquet(root / "city_band.parquet").city.unique()),
    )


@st.cache_data(show_spinner=False)
def selection(root, identity, city, band):
    return overview(root, city, band)


def reset():
    st.session_state.city = "All cities"
    st.session_state.band = "All"
    st.toast("Overview filters reset", icon=":material/restart_alt:")


def money(value):
    if value is None:
        return "Unavailable"
    return f"{'−' if value < 0 else ''}₹{abs(value):,.2f}"


def cards(t):
    items = [
        ("Delivered orders", f"{t['orders']:,}", "Unique non-test purchases"),
        ("Net GMV", money(t["net_gmv"]), f"Gross GMV {money(t['gross_gmv'])}"),
        ("Average order value", money(t["aov"]), "Gross GMV / delivered orders"),
        (
            "Contribution / order",
            money(t["contribution_per_order"]),
            f"Total {money(t['contribution'])}",
        ),
        (
            "Repeat rate",
            f"{t['repeat_pct']:.2f}%",
            f"{t['repeat_buyers']:,} of {t['customers']:,} buyers",
        ),
        (
            "On time",
            f"{t['on_time_pct']:.2f}%",
            f"{t['on_time_orders']:,.0f} of {t['orders']:,} orders",
        ),
    ]
    content = ""
    for title, value, detail in items:
        color = "loss" if value.startswith("−") else ""
        content += f'<div class="z-card"><span>{title}</span><strong class="{color}">{value}</strong><small>{detail}</small></div>'
    st.html(f'<div class="z-grid">{content}</div>')


def overview_page(identity, cities):
    a, b, c = st.columns([2, 2, 1], vertical_alignment="bottom")
    city = a.selectbox("City", ["All cities", *cities], key="city")
    st.session_state.setdefault("band", "All")
    band = b.segmented_control(
        "Placement time · IST",
        ["All", "Day", "Night"],
        required=True,
        key="band",
        width="stretch",
    )
    c.button("Reset", icon=":material/restart_alt:", on_click=reset, width="stretch")
    with st.skeleton(height=220):
        t, groups, weekly = selection(ROOT, identity, city, band)
    st.caption(
        f"SINCE LAUNCH   /   28 Sep – 22 Nov 2026   /   {city}   /   {band}   ·   Night runs from 00:00 until 04:00 IST."
    )
    if not t["orders"]:
        st.info(
            "No purchases in this selection. Per-order metrics are unavailable. Reset the filters to see all orders."
        )
        if t["fixed_cost"]:
            st.write("Fixed expense retained", money(t["fixed_cost"]))
        return
    cards(t)
    st.caption(
        "Repeat counts buyers with at least two purchases among buyers in this selection. On time includes deliveries at the promised minute."
    )
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown("**Weekly delivered orders**")
        st.plotly_chart(weekly_chart(weekly), config={"displayModeBar": False})
    with right.container(border=True):
        st.markdown("**Contribution per order by city · INR**")
        st.plotly_chart(city_chart(groups["city"]), config={"displayModeBar": False})
    st.subheader("Operating comparisons")
    for group in ["band", "city"]:
        frame = groups[group].copy()
        frame["orders"] = frame.orders.map(lambda n: f"{n:,.0f}")
        for col in ["gross_gmv", "net_gmv", "contribution", "contribution_per_order"]:
            frame[col] = frame[col].map(lambda v: "Unavailable" if pd.isna(v) else money(v))
        frame["on_time_pct"] = frame.on_time_pct.map(
            lambda v: "Unavailable" if pd.isna(v) else f"{v:.2f}%"
        )
        frame.columns = [
            group.title(),
            "Orders",
            "Gross GMV",
            "Net GMV",
            "Contribution",
            "Per order",
            "On time",
        ]
        st.dataframe(frame, hide_index=True)
    st.subheader("Margin bridge")
    st.caption(
        "INR · Expenses and refunds are shown as positive deductions. Only night orders carry store costs."
    )
    lines = [
        ("Gross GMV", "gross_gmv"),
        ("Linked refunds", "refunded_gmv"),
        ("Net GMV", "net_gmv"),
        ("Discounts", "discounts"),
        ("Delivery fees", "fees"),
        ("Net revenue", "net_revenue"),
        ("Riders", "rider_cost"),
        ("Packaging", "packaging_cost"),
        ("Variable contribution", "variable_contribution"),
        (f"Fixed cost · {t['store_nights']:,} store-nights", "fixed_cost"),
        ("Contribution", "contribution"),
        ("Full-cash sensitivity · contribution", "sensitivity_contribution"),
    ]
    bridge = pd.DataFrame(
        [(label, money(t[field])) for label, field in lines], columns=["Component", "INR"]
    )
    st.dataframe(bridge, hide_index=True, height="content")
    st.warning(
        "The cost sheet leaves goods recovery unspecified. The primary model deducts refunds before applying goods margin. The full-cash sensitivity deducts the entire refund after margin."
    )
    st.download_button(
        "Download selection CSV",
        pd.DataFrame([dict(city=city, band=band, **t)]).to_csv(index=False),
        "selection.csv",
        "text/csv",
        on_click="ignore",
    )


def quality(audit, cleaning, waterfall):
    st.subheader("Data quality")
    with st.expander(f"City spelling corrections · {audit['city_corrections']:,} raw rows"):
        st.caption(
            "Spelling changes overlap test and duplicate records. No purchases were removed for spelling."
        )
        mapping = pd.DataFrame(audit["city_mapping"])
        mapping["raw_city"] = mapping.raw_city.map(repr)
        st.dataframe(mapping, hide_index=True)
        st.write("Delivered purchases by canonical city", cleaning["delivered_by_city"])
    st.caption(
        f"Original orders from {cleaning['first_original']} to {cleaning['last_original']} · {cleaning['operating_dates']} operating dates · {cleaning['enabled_stores']} enabled stores"
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**From raw records to purchases**")
        st.dataframe(waterfall, hide_index=True, height="content")
        st.markdown("**Why records move**")
        count = audit["issues"]
        st.write(
            f"{count['utc_stamped']:,} legacy timestamps carry a UTC Z suffix. Convert them once to IST. App timestamps already represent local time."
        )
        st.write(
            f"{count['exact_extras']:,} exact repeats sit within {count['order_id_extras']:,} duplicate extras. We keep the earliest source row after matching business fields, city and instant."
        )
        st.write(
            f"Refunds keep their own event time. All {cleaning['refunds']:,} are linked to the original purchase, including {cleaning['post_window_refunds']:,} after the last operating date."
        )
        st.write(
            "Blank promo codes mean no promotion. Missing duration is expected on cancellations and refunds. Review flags alone never remove a purchase."
        )
        st.download_button(
            "Download audit JSON",
            (REPORTS / "audit.json").read_bytes(),
            "audit.json",
            "application/json",
            on_click="ignore",
        )
    with right:
        st.markdown("**Raw issue inventory**")
        search = (
            st.text_input("Search audit records", placeholder="Try UTC, promo or duration")
            .casefold()
            .strip()
        )
        rows = [
            (k.replace("_", " "), v)
            for k, v in audit["issues"].items()
            if search.replace(" ", "_") in k
        ]
        if rows:
            st.dataframe(
                pd.DataFrame(rows, columns=["Check", "Raw rows"]), hide_index=True, height="content"
            )
        else:
            st.info("No matching audit records.")
        st.caption("These counts can overlap. The waterfall removes each record once.")


def result_cell(value):
    if isinstance(value, str) and value.replace(".", "", 1).lstrip("-").isdigit():
        return display(Decimal(value))
    return display(value)


def questions(answers):
    st.subheader("Questions & SQL")
    st.caption(
        "Official populations stay fixed. Q1 spans all 16 weeks. Q10 and Q11 use raw records. Operating comparisons start at launch."
    )
    st.warning("Q12 reports a point estimate. Randomisation and uncertainty checks are pending.")
    with st.container(horizontal=True):
        for ext, mime in [
            ("csv", "text/csv"),
            ("json", "application/json"),
            ("md", "text/markdown"),
        ]:
            name = "answers." + ext
            st.download_button(
                f"Download {ext.upper()}",
                (REPORTS / name).read_bytes(),
                name,
                mime,
                on_click="ignore",
            )
        if st.button("Verify saved answers", icon=":material/fact_check:"):
            progress = st.progress(0, text="Opening prepared tables")
            try:
                verify_answers(
                    ROOT, lambda i, n: progress.progress(i / n, text=f"Checked {i} of {n} queries")
                )
            except (ValueError, duckdb.Error, OSError) as error:
                st.error(str(error))
            else:
                st.toast("All 12 queries match the saved answers", icon="✅")
            finally:
                progress.empty()
    term = (
        st.text_input("Search questions", placeholder="Try Q6, refunds or experiment")
        .strip()
        .casefold()
    )
    matched = [a for a in answers if term in (a["id"] + " " + a["question"]).casefold()]
    if not matched:
        st.info("No matching questions.")
    for a in matched:
        with st.container(border=True):
            st.markdown(f"**{a['id']} · {a['question']}**")
            st.caption(f"{a['population']} · {a['unit']}")
            frame = pd.DataFrame(
                [
                    {key.replace("_", " "): result_cell(value) for key, value in row.items()}
                    for row in a["results"]
                ]
            )
            st.dataframe(frame, hide_index=True, height="content")
            st.caption(a["assumptions"])
            with st.expander("SQL · " + a["sql_file"]):
                st.code(a["sql"], language="sql")


st.html(Path(__file__).with_name("dashboard.html"))
section = st.segmented_control(
    "Workspace",
    ["Overview", "Data Quality", "Questions & SQL"],
    default="Overview",
    required=True,
    label_visibility="collapsed",
    key="section",
)
if not complete(ROOT):
    st.error("Prepared files are missing. Rebuild from the repository root and refresh.")
    st.code(f'python -m zippto_night_owl run --output-dir "{ROOT}"', language="powershell")
    st.stop()
identity = checksum(REPORTS / "manifest.json")
with st.skeleton(height=80):
    audit, cleaning, answers, waterfall, cities = summaries(ROOT, identity)
if section == "Overview":
    overview_page(identity, cities)
elif section == "Data Quality":
    quality(audit, cleaning, waterfall)
else:
    questions(answers)
