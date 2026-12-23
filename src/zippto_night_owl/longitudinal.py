"""Weekly ITT comparisons, paired period contrasts and daytime spillover."""

import pandas as pd

from .clean import model
from .experiment import table
from .inference import compare, split
from .storage import save_table, write

PERIOD_METRICS = ("night_orders", "night_variable_contribution", "night_sensitivity_variable")
SPILLOVER = (
    "day_orders",
    "orders",
    "day_variable_contribution",
    "total_variable_contribution",
    "day_sensitivity_variable",
    "total_sensitivity_variable",
)
MEASURES = (*PERIOD_METRICS, *SPILLOVER, "night_gross_gmv", "day_gross_gmv", "total_gross_gmv")


def paired(panel):
    if panel.duplicated(["customer_id", "week"]).any() or set(panel.week) != set(range(1, 9)):
        raise ValueError("Expected one record per customer in weeks 1 through 8")

    def rates(rows, n):
        groups = rows.groupby(["customer_id", "experiment_group"])
        if not groups.size().eq(n).all():
            raise ValueError("Incomplete customer periods")
        return groups[list(PERIOD_METRICS)].sum() / n

    change = rates(panel[panel.week > 2], 6) - rates(panel[panel.week <= 2], 2)
    if change.isna().any().any():
        raise ValueError("Customer absent in a period")
    return change.reset_index()


def weekly_figure(rows, metric):
    import plotly.graph_objects as go

    frame = pd.DataFrame([r for r in rows if r["metric"] == metric])
    fig = go.Figure(
        go.Scatter(
            x=frame.week,
            y=frame.difference,
            mode="lines+markers",
            line_color="#19a99a",
            error_y=dict(type="data", array=frame.high - frame.difference, visible=True),
            hovertemplate="Week %{x} · difference %{y:.4f}<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_dash="dot", line_color="#8894a4")
    fig.update_layout(
        xaxis_title="Post-launch week",
        xaxis_dtick=1,
        yaxis_title="Free delivery minus control per assigned user",
        height=330,
        title=metric.replace("_", " ").title() + " · 95% intervals",
        margin=dict(t=55, b=30),
    )
    return fig


def comparison(rows):
    lines = [
        "| Measure | Free delivery | Control | Difference [95% CI] | Raw p |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        label = (f"W{r['week']} " if "week" in r else "") + r["metric"].replace("_", " ")
        lines.append(
            f"| {label} | {r['free_delivery_estimate']:.5f} | {r['control_estimate']:.5f} | {r['difference']:+.5f} [{r['low']:.5f}, {r['high']:.5f}] | {r['p']:.4g} |"
        )
    return lines


def longitudinal(db, output, reports, users):
    model(db, "panel")
    # Compare every customer's exact count and DECIMAL sums, including zero weeks.
    mismatch = " or ".join(f"u.{k} is distinct from w.{k}" for k in MEASURES)
    if db.sql(f"""with w as (
        select customer_id,count(*) as n, sum(columns(* exclude(customer_id,experiment_group,week,week_start,converted))) as "\\0"
        from user_weeks group by customer_id)
        select count(*) from w full join user_outcomes u using(customer_id)
        where w.n is distinct from 8 or {mismatch}""").fetchone()[0]:
        raise ValueError("Weekly totals differ from full-period user outcomes")
    panel = db.table("user_weeks").df()
    save_table(db, output, "user_weeks")
    weekly = []
    for week, frame in panel.groupby("week"):
        arms = split(frame)
        for metric in (*MEASURES, "converted"):
            weekly.append(
                dict(
                    week=int(week),
                    monday=str(frame.week_start.iloc[0].date()),
                    **compare(arms, metric),
                )
            )
    changes = split(paired(panel))
    for key in PERIOD_METRICS[:2]:
        fig = weekly_figure(weekly, key)
        write(output / "charts" / f"{key}.html", fig.to_html(div_id=key, include_plotlyjs=True))
    novelty = [compare(changes, m) for m in PERIOD_METRICS]
    arms = split(users)
    spill = [compare(arms, m) for m in SPILLOVER]
    association = (
        users.groupby("converted", as_index=False)
        .agg(
            users=("customer_id", "size"),
            pre_day_orders=("pre_orders", "mean"),
            pre_active_share=("pre_active", "mean"),
            post_day_orders=("day_orders", "mean"),
            post_day_contribution=("day_variable_contribution", "mean"),
        )
        .to_dict("records")
    )
    for name, rows in [
        ("weekly", weekly),
        ("novelty", novelty),
        ("spillover", spill),
        ("association", association),
    ]:
        table(reports, name, rows)
    write(
        reports / "weekly.md",
        "\n".join(
            [
                "# Weekly assignment comparisons",
                "",
                "Each week uses all assigned users. Count and INR are per user. Conversion means are proportions with differences in percentage points. Intervals are pointwise and unadjusted. The same people contribute to multiple weeks.",
                "",
                *comparison(weekly),
                "",
            ]
        ),
    )
    write(
        reports / "spillover.md",
        "\n".join(
            [
                "# Persistence and daytime substitution",
                "",
                "Exploratory, unadjusted contrasts. Counts and INR use the assigned population, including nonbuyers.",
                "",
                "## Change in treatment effect",
                "",
                "Per-person weekly rate in weeks 3–8 minus rate in weeks 1–2, then free delivery minus control. Negative estimates indicate a smaller later contrast.",
                "",
                *comparison(novelty),
                "",
                "## Assignment effects over eight weeks",
                "",
                *comparison(spill),
                "",
                "## Self-selected buyers",
                "",
                *[
                    f"- {'Night buyers' if r['converted'] else 'Other assigned users'} (n={r['users']:,}) averaged {r['pre_day_orders']:.3f} day purchases before launch and {r['post_day_orders']:.3f} after launch."
                    for r in association
                ],
                "",
                "Purchasing at night is a post-assignment choice. These associations can reflect pre-existing activity and buyer composition. They cannot identify a causal change in habits. The arm comparison measures an offer in shared stores with roughly half assigned free delivery. Interference and capacity may change under full rollout. Eight weeks cannot establish lifetime value.",
                "",
            ]
        ),
    )
