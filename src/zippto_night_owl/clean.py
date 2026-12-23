"""Normalize events, check relationships and reconcile distinct analytical grains."""

from importlib.resources import files

import pandas as pd

from .config import END, LAUNCH, START
from .storage import dump, save_table, write

CITIES = {
    "Bengaluru": ["bengaluru", "blr", "bangalore"],
    "Mumbai": ["mumbai", "bombay"],
    "Gurugram": ["gurugram", "gurgaon"],
    "Hyderabad": ["hyd", "hyderabad"],
}


def model(db, name):
    db.execute(files(__package__).joinpath(f"sql/models/{name}.sql").read_text(encoding="utf-8"))


def reject(db, output, reason, query):
    db.execute(f"create or replace temp view quarantine as {query}")
    n = db.sql("select count(*) from quarantine").fetchone()[0]
    if n:
        save_table(db, output, "quarantine")
        raise ValueError(f"{reason} ({n} records). Inspect quarantine.parquet in {output}")


def dimensions(db, output):
    for name, key in (
        ("customers", "customer_id"),
        ("stores", "store_id"),
        ("riders", "rider_id"),
        ("experiment_assignment", "customer_id"),
    ):
        reject(
            db,
            output,
            f"Invalid or duplicate {name} key",
            f"select * from raw_{name} qualify count(*) over(partition by {key}) > 1 or trim({key})=''",
        )
        if name != "experiment_assignment":
            reject(
                db,
                output,
                f"Unknown {name} city",
                f"select * from raw_{name} where city not in (select canonical from city_names)",
            )
    reject(
        db,
        output,
        "Invalid night flag",
        "select * from raw_stores where night_enabled not in ('True','False')",
    )
    db.execute("""
        create table stores as select store_id,city,night_enabled::boolean as night_enabled from raw_stores;
        create table riders as select rider_id,city from raw_riders;
        create table customers as select customer_id,city,signup_date::date as signup_date from raw_customers;
        create table assignments as select customer_id,experiment_group,assigned_at::date as assigned_at from raw_experiment_assignment;
    """)
    reject(
        db,
        output,
        "Customer/assignment mismatch",
        """
        select a.*,c.customer_id as registered_id
        from assignments a full join customers c using(customer_id) cross join calendar_contract
        where a.customer_id is null or c.customer_id is null or assigned_at<>launch_day
           or experiment_group not in ('control','free_delivery')""",
    )


def reconcile(db, summary, reports):
    def row(sql):
        return db.sql(sql).fetchone()[0]

    raw = summary["issues"]["raw_rows"]
    removed = row("select count(*) from duplicates")
    events = row("select count(*) from events")
    tests = row("select count(*) from events where is_test")
    cancels = row("select count(*) from events where not is_test and status='CANCELLED'")
    refunds = row("select count(*) from refunds")
    delivered = row("select count(*) from delivered")
    if not (
        raw == events + removed == delivered + tests + cancels + refunds + removed
        and events == row("select count(distinct order_id) from events")
        and removed == summary["issues"]["order_id_extras"]
        and delivered == row("select count(distinct order_id) from delivered")
        and refunds == row("select coalesce(sum(refund_count),0) from delivered")
        and row("select count(*) from user_outcomes") == row("select count(*) from assignments")
        and row("select sum(orders) from user_outcomes")
        == row("select count(*) from delivered where post_launch")
        and row("select sum(orders) from user_weeks")
        == row("select sum(orders) from user_outcomes")
    ):
        raise ValueError("Event, refund or outcome counts failed reconciliation")
    waterfall = [
        ("Raw events", 0, raw),
        ("Duplicate extras", removed, events),
        ("Test events", tests, events - tests),
        ("Cancelled", cancels, events - tests - cancels),
        ("Linked refunds routed to separate ledger", refunds, delivered),
    ]
    write(
        reports / "waterfall.csv",
        pd.DataFrame(waterfall, columns=["stage", "removed", "remaining"]).to_csv(
            index=False, lineterminator="\n"
        ),
    )
    first, last = db.sql(
        "select min(event_ist::date), max(event_ist::date) from events where status<>'REFUNDED' and not is_test"
    ).fetchone()
    result = {
        "first_original": first,
        "last_original": last,
        "unique_events": events,
        "delivered": delivered,
        "refunds": refunds,
        "post_window_refunds": row(
            "select count(*) from refunds cross join calendar_contract where refund_ist::date > last_day"
        ),
        "test_rows_without_customer": row(
            "select count(*) from raw_orders anti join customers using(customer_id) where is_test='True'"
        ),
        "enabled_stores": row("select count(*) from stores where night_enabled"),
        "operating_dates": row("select count(distinct order_date) from store_calendar"),
        "store_nights": row("select count(*) from store_calendar"),
        "assignments": dict(
            db.sql(
                "select experiment_group,count(*) from user_outcomes group by 1 order by 1"
            ).fetchall()
        ),
        "inactive_assigned_users": row("select count(*) from user_outcomes where orders=0"),
        "user_weeks": row("select count(*) from user_weeks"),
    }
    mapping = db.sql("""select raw_city, city, count(*) as raw_rows,
                        countif(raw_city <> city) as corrected_rows
                        from normalized group by all order by city, raw_city""").df()
    totals = dict(
        db.sql("select city,count(*) from delivered group by city order by city").fetchall()
    )
    result["delivered_by_city"] = totals
    dump(reports / "cleaning.json", result)
    if (reports / "audit.md").exists():
        summary["city_mapping"] = mapping.to_dict("records")
        summary["city_corrections"] = int(mapping.corrected_rows.sum())
        dump(reports / "audit.json", summary)
        write(reports / "city_mapping.csv", mapping.to_csv(index=False, lineterminator="\n"))
        lines = [
            "## City spellings",
            "",
            f"{summary['city_corrections']:,} raw rows changed spelling. Counts include duplicates and tests. These corrections remove no records.",
            "",
            "| Raw spelling | City | Raw rows | Changed |",
            "|---|---|---:|---:|",
        ]
        for r in mapping.itertuples():
            lines.append(f"| `{r.raw_city!r}` | {r.city} | {r.raw_rows:,} | {r.corrected_rows:,} |")
        lines += [
            "",
            "### Clean delivered purchases",
            "",
            *[f"- {city} — {n:,}" for city, n in totals.items()],
        ]
        path = reports / "audit.md"
        write(path, path.read_text(encoding="utf-8") + "\n" + "\n".join(lines) + "\n")


def clean(db, output, reports, summary, start=START, launch=LAUNCH, end=END):
    (output / "quarantine.parquet").unlink(missing_ok=True)
    db.execute(
        "create table calendar_contract as select ? as first_day, ? as launch_day, ? as last_day",
        [start, launch, end],
    )
    db.register(
        "city_names",
        pd.DataFrame(
            [(a, c) for c, names in CITIES.items() for a in names], columns=["alias", "canonical"]
        ),
    )
    dimensions(db, output)
    critical = (
        "missing_order_id",
        "invalid_test_flag",
        "unknown_status",
        "refund_id_status_mismatch",
        "source_time_mismatch",
        "unexpected_gmv_sign",
        "missing_duration_delivered",
    )
    for issue in critical:
        if summary["issues"][issue]:
            raise ValueError(f"{issue} in orders.csv. Inspect audit.json for source rows")
    reject(
        db,
        output,
        "Unexpected numeric format or precision",
        r"""
        select * from raw_orders where not regexp_full_match(gmv,'-?[0-9]+(\.[0-9]{1,2})?')
        or not regexp_full_match(discount,'[0-9]+(\.[0-9]{1,2})?')
        or not regexp_full_match(delivery_fee,'[0-9]+(\.[0-9]{1,2})?')
        or not regexp_full_match(promised_minutes,'[0-9]+(\.[0-9]{1,2})?')
        or (delivered_minutes<>'' and not regexp_full_match(delivered_minutes,'[0-9]+(\.[0-9]{1,2})?'))""",
    )
    model(db, "events")
    reject(
        db,
        output,
        "Conflicting duplicate events",
        "select * from normalized join conflicts using(order_id)",
    )
    reject(
        db,
        output,
        "Unexpected city, timestamp or dimension relationship",
        """
        select n.* from normalized n left join stores s using(store_id)
        left join customers c using(customer_id) left join riders r using(rider_id)
        where n.instant is null or n.city is null or n.city is distinct from s.city
           or n.city is distinct from r.city or (not is_test and n.city is distinct from c.city)""",
    )
    model(db, "purchases")
    reject(
        db,
        output,
        "Purchase outside calendar or disabled night store",
        """
        select p.* from purchases p join stores using(store_id)
        where order_date not between first_day and last_day
           or (band='Night' and (not night_enabled or not post_launch))""",
    )
    reject(
        db,
        output,
        "Unmatched or inconsistent refund",
        """
        select r.* from refund_candidates r left join purchases p on r.parent_id=p.order_id
        where p.order_id is null or r.customer_id<>p.customer_id or r.store_id<>p.store_id
           or r.rider_id<>p.rider_id or r.city<>p.city or r.refund_ist<p.placed_ist""",
    )
    model(db, "cohorts")
    reject(
        db,
        output,
        "Refund exceeds gross GMV",
        "select * from delivered where refunded_gmv>gross_gmv",
    )
    reconcile(db, summary, reports)
    for table in (
        "stores",
        "customers",
        "riders",
        "assignments",
        "duplicates",
        "events",
        "delivered",
        "refunds",
        "store_calendar",
        "user_outcomes",
        "user_weeks",
    ):
        save_table(db, output, table)
