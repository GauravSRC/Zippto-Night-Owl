"""Shared read-only queries, figures and a small allow-listed export."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .answers import query
from .economics import records
from .storage import atomic, prepared

REPORT_FILES = (
    "answers.csv",
    "answers.json",
    "answers.md",
    "audit.json",
    "audit.md",
    "city_mapping.csv",
    "issues.csv",
    "cleaning.json",
    "waterfall.csv",
    "bridge.json",
    "bridge.md",
    "manifest.json",
)
REQUIRED_VIEWS = (
    "city_band",
    "order_economics",
    "delivered",
    "user_outcomes",
    "issues",
    "bridge",
    "store_nights",
)
TEAL = "#20b6a6"
RED = "#ef636e"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def complete(root):
    return all((root / "reports" / f).is_file() for f in REPORT_FILES) and all(
        (root / f"{name}.parquet").is_file() for name in REQUIRED_VIEWS
    )


def overview(root, city="All cities", band="All"):
    """Filter only the overview. Re-pool complete city-band facts at each grain."""
    with prepared(root) as db:
        db.execute(
            """create temp table selection as
            select * from city_band where (?='All cities' or city=?) and (?='All' or band=?)""",
            [city, city, band, band],
        )
        db.execute("""create temp table buyers as
            select customer_id, order_id, week_number, order_date, d.band
            from delivered d join selection s using(city,band)
            where post_launch""")
        total = records(
            db,
            """
            with amounts as (
                select sum(columns(* exclude(city,band))) as "\\0" from selection
            ), frequency as (
                select customer_id,count(distinct order_id) as n from buyers group by customer_id
            ), totals as (
                select count(*) as customers, count(*) filter(n>=2) as repeat_buyers from frequency
            )
            select *, gross_gmv/nullif(orders,0) as aov,
                contribution/nullif(orders,0) as contribution_per_order,
                100.0*on_time_orders/nullif(orders,0) as on_time_pct,
                100.0*repeat_buyers/nullif(customers,0) as repeat_pct
            from amounts cross join totals""",
        )[0]
        groups = {}
        for key in ("city", "band"):
            groups[key] = db.sql(f"""
                select {key}, sum(orders) as orders, sum(gross_gmv) as gross_gmv,
                       sum(net_gmv) as net_gmv, sum(contribution) as contribution,
                       sum(contribution)/nullif(sum(orders),0) as contribution_per_order,
                       100.0*sum(on_time_orders)/nullif(sum(orders),0) as on_time_pct
                from selection group by {key} order by {key}""").df()
        weekly = db.sql("""
            with weeks as (
                select distinct date_trunc('week',order_date) as monday from store_nights
            ), bands as (select distinct band from selection)
            select monday,bands.band,count(order_id) as orders
            from weeks cross join bands left join buyers b
              on monday=date_trunc('week',b.order_date) and b.band=bands.band
            group by all order by monday,bands.band""").df()
    return total, groups, weekly


def weekly_chart(weekly):
    import plotly.graph_objects as go

    fig = go.Figure()
    for band, frame in weekly.groupby("band"):
        fig.add_scatter(
            x=frame.monday,
            y=frame.orders,
            name=band,
            mode="lines+markers",
            line=dict(color=TEAL if band == "Day" else "#9794f5", width=3),
            hovertemplate="%{x|%d %b} · %{y:,} orders<extra>%{fullData.name}</extra>",
        )
    fig.update_xaxes(tickformat="%d %b")
    fig.update_yaxes(rangemode="tozero", tickformat=",")
    return style(fig)


def city_chart(cities):
    import plotly.graph_objects as go

    frame = cities.sort_values("contribution_per_order")
    values = frame.contribution_per_order
    fig = go.Figure(
        go.Bar(
            x=values,
            y=frame.city,
            orientation="h",
            marker_color=[RED if v < 0 else TEAL for v in values],
            texttemplate="₹%{x:,.2f}",
            textposition="auto",
            hovertemplate="%{y} · ₹%{x:,.2f} per order<extra></extra>",
        )
    )
    fig.update_xaxes(tickprefix="₹", zeroline=True)
    return style(fig)


def style(fig):
    fig.update_layout(
        height=265,
        margin=dict(l=0, r=14, t=12, b=0),
        legend=dict(orientation="h", y=1.15),
        bargap=0.42,
        transition_duration=0,
    )
    return fig


def verify_answers(root, progress=None):
    saved = read_json(root / "reports/answers.json")
    if len(saved) != 12:
        raise ValueError("Incomplete answer registry")
    with prepared(root) as db:
        for i, entry in enumerate(saved, 1):
            path, sql = query(i)
            results = json.loads(json.dumps(records(db, sql), default=str))
            if (entry["id"], entry["sql_file"], entry["sql"], entry["results"]) != (
                f"Q{i}",
                path,
                sql,
                results,
            ):
                raise ValueError(f"Q{i} differs from the saved report")
            if progress:
                progress(i, len(saved))
    return len(saved)


def export(root):
    root = Path(root)
    _, groups, weekly = overview(root)
    target = root / "zippto_review.zip"
    figures = {
        "weekly_orders": weekly_chart(weekly),
        "city_contribution": city_chart(groups["city"]),
    }
    with atomic(target) as temp, ZipFile(temp, "w", compression=ZIP_DEFLATED) as archive:
        for name in REPORT_FILES:
            archive.write(root / "reports" / name, "reports/" + name)
        for name, fig in figures.items():
            fig.update_layout(title=name.replace("_", " ").title() + " · Since launch", margin_t=68)
            archive.writestr(f"charts/{name}.html", fig.to_html(include_plotlyjs=True, div_id=name))
    return target
