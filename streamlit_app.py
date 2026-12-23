"""Local Streamlit reader. Only the CLI and notebook build artifacts."""

import os
import platform
import sys
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

# Community Cloud may retain an installed wheel across source-only updates.
# Keep all local imports aligned with the checked-out entrypoint.
if sys.path[0] != str(Path(__file__).resolve().parent / "src"):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from zippto_night_owl.answers import display
from zippto_night_owl.ask_view import ask_page
from zippto_night_owl.config import END, LAUNCH, START
from zippto_night_owl.metrics import PERIODS, Filters, details
from zippto_night_owl.review import (
    city_chart,
    complete,
    overview,
    read_json,
    verify_answers,
    weekly_chart,
)
from zippto_night_owl.scenario_view import scenario_page
from zippto_night_owl.snapshot import validate
from zippto_night_owl.storage import checksum
from zippto_night_owl.views import experiment_page, forecast_page

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
HERE = Path(__file__).resolve().parent
DEFAULT = (
    HERE / "artifacts"
    if (HERE / "artifacts/reports/manifest.json").is_file()
    else HERE / "app_data"
)
ROOT = Path(os.environ.get("ZIPPTO_ARTIFACTS", DEFAULT)).resolve()
REPORTS = ROOT / "reports"


@st.cache_data(show_spinner=False)
def checked_bundle(root, identity):
    return validate(root)["schema"]


@st.cache_data(show_spinner=False)
def summaries(root, identity):
    reports = root / "reports"
    return (
        read_json(reports / "audit.json"),
        read_json(reports / "cleaning.json"),
        read_json(reports / "answers.json"),
        pd.read_csv(reports / "waterfall.csv"),
        pd.read_parquet(root / "stores.parquet"),
    )


@st.cache_data(show_spinner=False, max_entries=64)
def selection(root, identity, filters):
    return overview(root, filters=filters)


@st.cache_data(show_spinner=False, max_entries=32)
def sample(root, identity, filters, term):
    return details(root, filters, term)


def change_city():
    st.session_state.store = "All stores"


def reset():
    st.session_state.city = "All cities"
    st.session_state.period = "Since launch"
    st.session_state.arm = "All"
    st.session_state.pop("window", None)
    st.session_state.detail_open = False
    st.session_state.lookup = ""
    change_city()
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


def overview_page(identity, stores):
    st.caption(
        "These filters apply to Overview only. Experiment and official answers retain their published populations."
    )
    a, b, c = st.columns([2, 2, 1], vertical_alignment="bottom")
    city = a.selectbox(
        "City",
        ["All cities", *sorted(stores.city.unique())],
        key="city",
        on_change=change_city,
        persist_state="session",
    )
    st.session_state.setdefault("band", "All")
    band = b.segmented_control(
        "Placement time · IST",
        ["All", "Day", "Night"],
        required=True,
        key="band",
        width="stretch",
        persist_state="session",
    )
    c.button("Reset", icon=":material/restart_alt:", on_click=reset, width="stretch")
    d, e, f = st.columns(3)
    options = stores if city == "All cities" else stores[stores.city == city]
    store = d.selectbox(
        "Store", ["All stores", *sorted(options.store_id)], key="store", persist_state="session"
    )
    period = e.selectbox(
        "Observation window",
        ["Since launch", "Custom dates", *list(PERIODS)[1:]],
        key="period",
        persist_state="session",
    )
    group = f.selectbox(
        "Assignment", ["All", "control", "free_delivery"], key="arm", persist_state="session"
    )
    if period == "Custom dates":
        dates = st.date_input(
            "Inclusive dates · launch 28 Sep 2026",
            min_value=START,
            max_value=END,
            key="window",
            value=(LAUNCH, END),
            persist_state="session",
        )
        if not dates or len(dates) != 2:
            st.info("Choose the end of the date range.")
            return
    else:
        dates = PERIODS[period]
    filters = Filters(city, band, *dates, group, store)
    with st.skeleton(height=220):
        t, groups, weekly = selection(ROOT, identity, filters)
    st.markdown(
        f"**{period} · {dates[0]:%d %b %Y} – {dates[1]:%d %b %Y}**  /  {city}  /  {store}  /  {band} hours  /  {group} assignment"
    )
    st.caption(
        f"Night 00:00–04:00 IST, excluding 04:00 · Launch 28 Sep 2026 · {t['assigned_users']:,} assigned users in the selected geography and arm, including nonbuyers. Stores have no separate assignment roster."
    )
    if group != "All":
        st.caption(
            "Exploratory accounting only. Store-night costs use each arm’s original order shares and half of any empty-night expense. Assignment before launch denotes future group membership."
        )
    if not t["orders"]:
        st.info(
            "No purchases in this selection. Per-order metrics are unavailable. Reset the filters to see all orders."
        )
        if t["fixed_cost"]:
            st.write(
                "Fixed expense retained",
                money(t["fixed_cost"]),
                "· Total contribution",
                money(t["contribution"]),
            )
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
    for group in ["band", "city", "store_id"]:
        frame = groups[group].copy()
        frame["orders"] = frame.orders.map(lambda n: f"{n:,.0f}")
        for col in ["gross_gmv", "net_gmv", "contribution", "contribution_per_order"]:
            frame[col] = frame[col].map(lambda v: "Unavailable" if pd.isna(v) else money(v))
        frame["on_time_pct"] = frame.on_time_pct.map(
            lambda v: "Unavailable" if pd.isna(v) else f"{v:.2f}%"
        )
        frame.columns = [
            group.replace("_", " ").title(),
            "Orders",
            "Gross GMV",
            "Net GMV",
            "Contribution",
            "Per order",
            "On time",
        ]
        st.dataframe(frame, hide_index=True)
    if st.toggle("Inspect delivered orders", key="detail_open"):
        term = st.text_input("Search order IDs", key="lookup", max_chars=60).strip()
        with st.skeleton(height=160):
            rows = sample(ROOT, identity, filters, term)
        st.caption(
            "Latest 100 matches at most. Use city, store and week or date controls to narrow the selection. Detail expense excludes empty nights."
        )
        if rows.empty:
            st.info("No matching orders.")
        else:
            st.dataframe(rows, hide_index=True)
            st.download_button(
                "Download visible orders",
                rows.to_csv(index=False),
                "orders_sample.csv",
                "text/csv",
                on_click="ignore",
            )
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
        pd.DataFrame([{**asdict(filters), **t}]).to_csv(index=False),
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
    st.caption(
        "Q12 gives the official point estimate. See Experiment for uncertainty and assumptions."
    )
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
section = st.pills(
    "Workspace",
    [
        "Overview",
        "Experiment",
        "Forecast",
        "Scenarios",
        "Report & decision",
        "Ask the data",
        "Data Quality",
        "Questions & SQL",
    ],
    default="Overview",
    required=True,
    label_visibility="collapsed",
    key="section",
)
if not complete(ROOT) or (ROOT == HERE / "app_data" and not (ROOT / "bundle.json").is_file()):
    st.error("Prepared files are missing. Rebuild from the repository root and refresh.")
    st.code(
        "python -m zippto_night_owl phase2 --output-dir artifacts\npython -m zippto_night_owl bundle --artifact-dir artifacts --output-dir app_data",
        language="powershell",
    )
    st.stop()
public = (ROOT / "bundle.json").is_file()
identity = checksum(ROOT / "bundle.json" if public else REPORTS / "manifest.json")
if public:
    try:
        version = checked_bundle(ROOT, identity)
    except (OSError, ValueError, KeyError) as exc:
        st.error(
            f"Dashboard data validation failed. Restore the complete app_data directory. {exc}"
        )
        st.stop()
    # Read the same revision as this entrypoint, even if imported modules survive a Cloud refresh.
    metadata = HERE / "src" / "zippto_night_owl" / "release.json"
    try:
        release_label = "Release " + str(read_json(metadata)["release"])
    except (OSError, ValueError, KeyError, TypeError):
        release_label = "Release metadata unavailable"
    st.caption(
        f"Zippto v1.1  ·  Dashboard schema {version}  ·  Snapshot {identity[:12]}  ·  {release_label}  ·  Python {platform.python_version()}  ·  Streamlit {st.__version__}"
    )
with st.skeleton(height=80):
    audit, cleaning, answers, waterfall, stores = summaries(ROOT, identity)
if section == "Overview":
    overview_page(identity, stores)
elif section == "Experiment":
    from zippto_night_owl.robustness_view import robustness_panel

    experiment_page(REPORTS)
    robustness_panel(REPORTS)
elif section == "Forecast":
    from zippto_night_owl.benchmark_view import model_panel
    from zippto_night_owl.outlook_view import outlook_panel

    forecast_page(REPORTS)
    outlook_panel(REPORTS, "forecast")
    model_panel(REPORTS)
elif section == "Report & decision":
    from zippto_night_owl.documents import report_page

    if (REPORTS / "outlook.json").is_file() and (REPORTS / "robustness.json").is_file():
        projection = read_json(REPORTS / "outlook.json")["primary"]
        adjusted = read_json(REPORTS / "robustness.json")["adjustments"][0]["adjusted"]
        lift = read_json(REPORTS / "effects.json")[0]["lift_pct"]
        st.markdown("### Keep paid delivery as the reference")
        st.write(
            f"The fee waiver raised night orders per user by {lift:.2f}%. Across all hours, the adjusted variable contribution effect was INR {adjusted['difference']:.2f} per assigned user. At unchanged city margins, projected four-week operating contribution is INR {projection['contribution']:,.0f} after store expenses."
        )
        st.caption(
            "Test a capped discount only with a contribution hurdle and service and refund guardrails. Evaluate schedule changes separately. See Forecast for the break-even grid."
        )
    report_page(HERE)
elif section == "Scenarios":
    from zippto_night_owl.outlook_view import outlook_panel

    scenario_page(ROOT, identity)
    outlook_panel(REPORTS, "scenario")
elif section == "Ask the data":
    from zippto_night_owl.study_view import study_panel

    ask_page(ROOT, identity)
    study_panel(REPORTS)
elif section == "Data Quality":
    quality(audit, cleaning, waterfall)
else:
    questions(answers)
