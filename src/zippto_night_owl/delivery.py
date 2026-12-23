"""Offline reviewer archive, separate from the app's runtime tables."""

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from .bundle import REPORTS
from .longitudinal import weekly_figure
from .review import city_chart, overview, read_json, verify_answers, weekly_chart
from .storage import atomic, prepared, write

EXTRA = ("association.json", "balance.json", "forecast_predictions.csv", "weekly.md")
RELEASE = read_json(Path(__file__).with_name("release.json"))
STATUS = f"{RELEASE['dashboard']} · {RELEASE['observed']} Checked {RELEASE['verified_utc']}"


def forecast_figure(reports, city="All cities"):
    import plotly.graph_objects as go

    past = pd.read_csv(reports / "daily_demand.csv")
    if city != "All cities":
        past = past[past.city == city]
    past = past.groupby("order_date", as_index=False).orders.sum()
    frame = pd.read_csv(reports / "forecast_daily.csv")
    frame = frame[frame.city == city]
    fig = go.Figure()
    fig.add_scatter(x=past.order_date, y=past.orders, name="Observed", line_color="#8795cc")
    for level, alpha in ((95, 0.13), (80, 0.24)):
        fig.add_scatter(
            x=frame.start,
            y=frame[f"high{level}"],
            mode="lines",
            line_width=0,
            showlegend=False,
            hoverinfo="skip",
        )
        fig.add_scatter(
            x=frame.start,
            y=frame[f"low{level}"],
            mode="lines",
            line_width=0,
            fill="tonexty",
            fillcolor=f"rgba(29,176,157,{alpha})",
            name=f"{level}% interval",
            hoverinfo="skip",
        )
    fig.add_scatter(x=frame.start, y=frame.expected, name="Expected", line_color="#19a99a")
    fig.update_layout(
        title=f"{city} · Night orders as of 22 Nov 2026",
        height=375,
        margin=dict(t=60, l=0, b=12, r=12),
        legend=dict(orientation="h"),
        yaxis_title="Orders",
    )
    return fig


def review_data(root):
    with prepared(root, ("user_outcomes", "daily_demand")) as db:
        for name, sql in {
            "user_outcomes": "select * exclude(customer_id) from user_outcomes order by customer_id",
            "daily_demand": "select * from daily_demand order by order_date,city",
        }.items():
            with atomic(root / "review_data" / f"{name}.parquet") as temp:
                db.sql(sql).write_parquet(str(temp), compression="zstd")


def export_phase2(root):
    from plotly.offline import get_plotlyjs

    root = Path(root)
    reports = root / "reports"
    if read_json(reports / "manifest.json")["analysis"] != "phase2":
        raise ValueError("Run the extended analysis before exporting")
    verify_answers(root)
    review_data(root)
    _, groups, weekly = overview(root)
    weekly_rows = read_json(reports / "weekly.json")
    figures = {
        "city_all_hours": city_chart(groups["city"]).update_layout(
            title="Contribution per order · All hours since launch · INR", margin_t=55
        ),
        "orders": weekly_chart(weekly).update_layout(
            title="Delivered orders · All hours since launch", margin_t=65
        ),
        "night_frequency": weekly_figure(weekly_rows, "night_orders"),
        "night_contribution": weekly_figure(weekly_rows, "night_variable_contribution"),
        "forecast": forecast_figure(reports),
    }
    files = {"reports/" + n: (reports / n).read_bytes() for n in (*REPORTS, *EXTRA)}
    files["charts/plotly.min.js"] = get_plotlyjs().encode()
    for name, fig in figures.items():
        files[f"charts/{name}.html"] = fig.to_html(
            include_plotlyjs="plotly.min.js", div_id=name
        ).encode()
    for name in ("user_outcomes", "daily_demand"):
        key = f"review_data/{name}.parquet"
        files[key] = (root / key).read_bytes()
    omissions = sorted(
        p.name for p in root.glob("*.parquet") if p.stem not in ("user_outcomes", "daily_demand")
    )
    inventory = dict(
        version=2,
        deployment=STATUS,
        source=read_json(reports / "manifest.json")["source"],
        omitted_parquet=omissions,
        notes=[
            "Extract together to open the charts offline.",
            "One record per assigned user in source order by customer key. Identifiers omitted. Resample whole rows.",
            "City demand includes all operating dates. Source, order, weekly and intermediate records are omitted to limit size and exposure.",
            "This ZIP is for review. app_data is built separately.",
        ],
        files={
            name: dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            for name, data in files.items()
        },
    )
    files["inventory.json"] = (json.dumps(inventory, indent=2) + "\n").encode()
    target = root / "zippto_phase2_review.zip"
    with atomic(target) as temp:
        with ZipFile(temp, "w", ZIP_DEFLATED) as z:
            for name, contents in files.items():
                z.writestr(name, contents)
        with ZipFile(temp) as z:
            if z.testzip() is not None or set(z.namelist()) != set(files):
                raise ValueError("Review ZIP validation failed")
    write(root / "phase2_inventory.json", files["inventory.json"].decode())
    return target
