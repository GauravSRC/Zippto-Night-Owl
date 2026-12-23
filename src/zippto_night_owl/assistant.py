"""Allowlisted aggregate queries and local evidence. No model text reaches DuckDB."""

from dataclasses import dataclass, replace
from datetime import date

import pandas as pd

from .answers import display, query
from .config import END, LAUNCH, START
from .metrics import Filters, calculate
from .review import read_json
from .routing import CITIES, validate
from .storage import checksum, prepared

REPO = "https://github.com/GauravSRC/Zippto-Night-Owl/blob/main/"
SCOPE = f"{LAUNCH} – {END} IST"
ACCOUNTING = "Primary INR contribution applies goods margin after refunds, then deducts rider, pack and calendar costs. Arm shares are accounting allocations."
DEFINITIONS = {
    "orders": "Delivered non-test purchases",
    "gross_gmv": "Gross INR before discounts and refunds",
    "net_gmv": "Gross INR less linked refunds",
    "aov": "Gross INR per purchase",
    "on_time_pct": "Delivered within or at promise / purchases, %",
    "repeat_pct": "Buyers with two or more purchases / buyers, %",
    "contribution": "Operating contribution in INR",
    "contribution_per_order": "Operating INR per purchase",
}


@dataclass
class Answer:
    kind: str
    summary: str
    rows: list
    scope: str
    definition: str
    evidence: str
    source: str
    snapshot: str


class Trace:
    """Record only the statements actually issued by metrics.calculate."""

    def __init__(self, db):
        self.db = db
        self.statements = []

    def execute(self, sql, params=None):
        self.statements.append(f"-- Bound parameters {params or []}\n{sql.strip()}")
        return self.db.execute(sql, params or [])

    def sql(self, sql):
        self.statements.append(sql.strip())
        return self.db.sql(sql)


def shown(value):
    if pd.isna(value):
        return "unavailable"
    if isinstance(value, str):
        return value
    return display(value)


def compact(rows):
    return " · ".join(
        ", ".join(f"{k.replace('_', ' ')} {shown(v)}" for k, v in row.items()) for row in rows
    )


def dispatch(root, request):
    req = validate(request)
    intent = req["intent"]
    reports = root / "reports"
    manifest = read_json(reports / "manifest.json")
    identity = checksum(
        root / "bundle.json" if (root / "bundle.json").exists() else reports / "manifest.json"
    )
    provenance = (
        f"{manifest['source']} · snapshot {identity[:12]} · source {manifest['code_sha256'][:12]}"
    )

    def result(summary, rows, scope, definition, evidence, file, kind="Observed"):
        return Answer(kind, summary, rows, scope, definition, evidence, REPO + file, provenance)

    if intent == "official":
        n = req["question"]
        answer = read_json(reports / "answers.json")[n - 1]
        path, sql = query(n)
        if answer["sql"] != sql:
            raise ValueError("SQL version mismatch")
        window = (
            f"{START} – {END}"
            if n == 1
            else ("All raw event dates including later refunds" if n in (10, 11) else SCOPE)
        )
        band = "Night" if n in (7, 8, 12) else "All hours, with bands as shown"
        scope = f"{window} · All cities · {band} · both arms · {answer['population']}"
        rows = answer["results"]
        return result(
            compact(rows),
            rows,
            scope,
            f"{answer['question']} · {answer['unit']} · {answer['assumptions']}",
            f"reports/answers.json · Q{n} · {path} · no parameters\n{sql}",
            "reports/generated/answers.md",
        )
    if intent in ("experiment", "novelty", "spillover"):
        file = {"experiment": "effects", "novelty": "novelty", "spillover": "spillover"}[intent]
        effects = read_json(reports / f"{file}.json")
        rows = [
            {
                k: r[k]
                for k in (
                    "metric",
                    "difference",
                    "low",
                    "high",
                    "p",
                    "holm_p",
                    "lift_pct",
                    "lift_low",
                    "lift_high",
                )
                if k in r
            }
            for r in effects
        ]
        top = effects[0]
        users = top["free_delivery_n"] + top["control_n"]
        label = {
            "experiment": "Night orders and variable INR",
            "novelty": "Change in night orders per week",
            "spillover": "Day orders and total variable INR",
        }[intent]
        other = (
            effects[1] if intent == "experiment" else effects[3] if intent == "spillover" else None
        )

        def ci(r):
            return f"{r['difference']:+.5f} [{r['low']:+.5f}, {r['high']:+.5f}]"

        summary = label + " per user, 95% CI · " + ci(top)
        if other:
            summary += " and " + ci(other)
        if intent == "experiment":
            summary += f" · Frequency lift {top['lift_pct']:+.2f}%"
        band = "Day and all hours" if intent == "spillover" else "Night"
        scope = f"{SCOPE} · All cities · {band} · Free delivery minus control · {users:,} assigned users"
        method = {
            "experiment": "User means, conversion in percentage points and gross INR/order ratio. Holm over four outcomes. Lift intervals resample customers.",
            "novelty": "Paired weeks 3–8 minus 1–2 weekly means per person, then difference across arms. Exploratory.",
            "spillover": "Eight-week user means. Exploratory daytime and combined contrasts. Buyer associations cannot establish effects.",
        }[intent]
        return result(
            summary,
            rows,
            scope,
            method
            + " Variable INR excludes shared fixed costs. Sensitivity deducts full cash refunds.",
            f"reports/{file}.json · {method} {top['method']} · lower and upper 95% bounds. No filters.",
            "docs/EXPERIMENT_METHODS.md",
            "Randomized offer effect"
            if intent == "experiment"
            else "Exploratory randomized contrast",
        )
    city = req.get("city", "All cities")
    if intent == "forecast":
        meta = read_json(reports / "forecast.json")
        row = pd.read_csv(reports / "forecast_total.csv").set_index("city").loc[city].to_dict()
        holdout = meta["holdout"]
        return result(
            f"Expected night orders {row['expected']:,.1f} · 95% prediction range {row['low95']:,}–{row['high95']:,}",
            [row],
            f"As of {meta['as_of']} · {meta['from_date']} – {meta['through']} · {city} · Night · observed arm mix · 28 days",
            f"Conditional on the same footprint and policy. Limited history. Observed coverage {holdout['coverage_80']:.2%} at 80% and {holdout['coverage_95']:.2%} at 95%.",
            f"reports/forecast_total.csv and forecast.json · city = {city} · {meta['winner']} over the latest three matching weekdays. Sum simulated counts before quantiles. {meta['interval_method']}.",
            "docs/FORECAST_METHODS.md",
            "Conditional forecast",
        )
    if intent == "audit":
        audit = read_json(reports / "audit.json")
        issues = {**audit["issues"], "city_corrections": audit["city_corrections"]}
        return result(
            f"{issues['raw_rows']:,} raw events · {issues['order_id_extras']:,} duplicate extras · {issues['utc_stamped']:,} UTC · {issues['city_corrections']:,} city corrections",
            [{"issue": k, "rows": v} for k, v in issues.items()],
            "All raw dates including later refunds · all cities, bands and arms · raw rows before exclusions",
            "Flags overlap. Check equivalent business IDs before keeping the first source record. Convert UTC once and canonicalize city spellings. Keep legitimate outliers.",
            "reports/audit.json · audit.inspect_orders counts raw flags and differing canonical city spellings. No filters.",
            "reports/generated/audit.md",
        )
    f = Filters(
        city,
        req.get("band", "All"),
        date.fromisoformat(req["start"]) if "start" in req else LAUNCH,
        date.fromisoformat(req["end"]) if "end" in req else END,
        req.get("group", "All"),
    )
    with prepared(root, ("stores", "user_outcomes", "order_economics", "store_nights")) as db:
        trace = Trace(db)
        totals, groups, weekly = calculate(trace, f)
    metric = req.get("metric", "orders")
    scope = f"{f.start} – {f.end} IST · {city} · {f.band} hours · {f.group} assignment · {totals['orders']:,} purchases · {totals['customers']:,} buyers"
    if intent == "weekly":
        data = weekly.groupby("monday", as_index=False).orders.sum()
        rows = data.to_dict("records")
        summary = f"{totals['orders']:,} orders over {len(rows)} observed week segments"
    elif intent in ("ranking", "comparison"):
        key = "city" if intent == "ranking" else "band"
        if metric in ("aov", "repeat_pct"):
            comparisons = []
            for value in CITIES if key == "city" else ("Day", "Night"):
                selected = replace(f, **{key: value})
                with prepared(
                    root, ("stores", "user_outcomes", "order_economics", "store_nights")
                ) as db:
                    scoped = Trace(db)
                    t, _, _ = calculate(scoped, selected)
                    trace.statements.extend(scoped.statements)
                comparisons.append(
                    {key: value, metric: t[metric], "orders": t["orders"], "buyers": t["customers"]}
                )
            df = pd.DataFrame(comparisons)
        else:
            df = groups[key][list(dict.fromkeys([key, metric, "orders"]))]
        if intent == "ranking":
            df = df.sort_values(
                [metric, "city"],
                ascending=[req.get("direction", "desc") == "asc", True],
                na_position="last",
            ).head(req.get("k", len(CITIES)))
            scope += f" · {req.get('direction', 'desc')} · up to {req.get('k', len(CITIES))} cities"
        rows = df.to_dict("records")
        summary = " · ".join(f"{r[key]} {shown(r[metric])}" for r in rows) or "No observations"
    else:
        rows = [{metric: totals[metric], "orders": totals["orders"], "buyers": totals["customers"]}]
        summary = shown(totals[metric])
    return result(
        DEFINITIONS[metric] + " · " + summary,
        rows,
        scope,
        DEFINITIONS[metric] + ". " + ACCOUNTING,
        "\n\n".join(trace.statements),
        "src/zippto_night_owl/metrics.py",
    )
