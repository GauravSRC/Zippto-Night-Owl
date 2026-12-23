"""Reference results for explicitly labeled requests. No text parsing or routing."""

from functools import lru_cache
from math import isclose

import pandas as pd

from zippto_night_owl.answers import query
from zippto_night_owl.economics import records
from zippto_night_owl.language import CITIES, normalize
from zippto_night_owl.review import read_json
from zippto_night_owl.storage import prepared

from .trials import DATA


def same(left, right):
    if pd.isna(left) or pd.isna(right):
        return pd.isna(left) and pd.isna(right)
    try:
        return isclose(float(left), float(right), rel_tol=1e-10, abs_tol=1e-6)
    except (ValueError, TypeError):
        return str(left) == str(right)


def matches(actual, expected):
    return len(actual) == len(expected) and all(
        a.keys() == b.keys() and all(same(a[k], b[k]) for k in b)
        for a, b in zip(actual, expected, strict=True)
    )


def aggregate(db, r):
    start, end = r["start"], r["end"]
    city = r.get("city", "All cities")
    band = r.get("band", "All")
    arm = r["group"]
    sql = """select * from order_economics
    where order_date between ? and ? and (city=? or ?='All cities')
    and (band=? or ?='All') and (experiment_group=? or ?='All')"""
    values = [start, end, city, city, band, band, arm, arm]
    if r["intent"] == "weekly":
        return records(
            db,
            f"""select date_trunc('week',order_date)::timestamp monday,
                            count(*) orders from ({sql}) group by 1 order by 1""",
            values,
        )
    n, buyers, repeats, gross, net, timely, variable, allocated = db.execute(
        f"""
        select count(*), count(distinct customer_id),
            count(distinct customer_id) filter(purchases>1), sum(gross_gmv),sum(net_gmv),
            sum(on_time::int),sum(variable_contribution),sum(allocated_fixed)
        from (select *, count(*) over(partition by customer_id) purchases from ({sql}))""",
        values,
    ).fetchone()
    fixed, empty = db.execute(
        """select sum(fixed_cost),sum(unallocated) from store_nights
        where order_date between ? and ? and (city=? or ?='All cities') and ?<>'Day'""",
        [start, end, city, city, band],
    ).fetchone()
    overhead = float(fixed or 0) if arm == "All" else float(allocated or 0) + float(empty or 0) / 2
    operating = float(variable or 0) - overhead
    metrics = dict(
        orders=n,
        gross_gmv=gross or 0,
        net_gmv=net or 0,
        aov=float(gross) / n if n else None,
        on_time_pct=100 * timely / n if n else None,
        repeat_pct=100 * repeats / buyers if buyers else None,
        contribution=operating,
        contribution_per_order=operating / n if n else None,
    )
    metric = r["metric"]
    row = {"orders": n, metric: metrics[metric]}
    if r["intent"] == "overview" or metric in ("aov", "repeat_pct"):
        row["buyers"] = buyers
    return row


@lru_cache(None)
def expected(**r):
    op = r["intent"]
    reports = DATA / "reports"
    if op == "forecast":
        df = pd.read_csv(reports / "forecast_total.csv")
        return df[df.city == r["city"]].drop(columns="city").to_dict("records")
    if op == "audit":
        data = read_json(reports / "audit.json")
        return [
            {"issue": k, "rows": v}
            for k, v in {**data["issues"], "city_corrections": data["city_corrections"]}.items()
        ]
    if op in ("experiment", "spillover", "novelty"):
        name = "effects" if op == "experiment" else op
        columns = "metric difference low high p holm_p lift_pct lift_low lift_high".split()
        return [{k: x[k] for k in columns if k in x} for x in read_json(reports / f"{name}.json")]
    with prepared(DATA) as db:
        if op == "official":
            return records(db, query(r["question"])[1])
        if op == "weekly":
            return aggregate(db, r)
        if op == "overview":
            return [aggregate(db, r)]
        if op == "comparison":
            return [dict(aggregate(db, dict(r, band=b)), band=b) for b in ("Day", "Night")]
        if op != "ranking":
            raise ValueError(op)
        cities = [dict(aggregate(db, dict(r, city=c)), city=c) for c in CITIES]
        return sorted(cities, key=lambda x: x[r["metric"]], reverse=r["direction"] == "desc")[
            : r["k"]
        ]


def check(answer, r):
    proof = all(
        getattr(answer, key).strip()
        for key in "scope definition evidence source snapshot kind".split()
    )
    if r["intent"] == "official":
        proof = proof and query(r["question"])[1] in answer.evidence
    return dict(numeric=matches(answer.rows, expected(**normalize(r))), evidence=proof)
