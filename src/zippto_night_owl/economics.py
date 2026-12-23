"""Price purchases, then independently reconstruct totals from source components."""

from decimal import Decimal

from .audit import RATE_KEYS
from .clean import model
from .storage import dump, save_table, write

FACTS = ("rider_rates", "rates", "store_nights", "order_economics", "city_band", "bridge")


def price(db, costs):
    db.execute(
        """
        create table rates as select ?::decimal(9,4) as margin,
        ?::decimal(14,4) as packaging_cost, ?::decimal(14,4) as fixed_cost""",
        [Decimal(costs[k]) for k in RATE_KEYS],
    )
    db.execute("""create table rider_rates as
        select hour::integer as local_hour, rider_cost_per_order::decimal(14,4) as rider_cost
        from raw_cost_rider_by_hour order by local_hour""")
    model(db, "economics")
    model(db, "bridge")


def records(db, sql, params=None):
    result = db.execute(sql, params or [])
    keys = [c[0] for c in result.description]
    return [dict(zip(keys, row, strict=True)) for row in result.fetchall()]


def verify(db, costs):
    margin, pack, fixed = (Decimal(costs[k]) for k in RATE_KEYS)
    hourly = {
        int(h): Decimal(r)
        for h, r in db.sql(
            "select hour,rider_cost_per_order from raw_cost_rider_by_hour"
        ).fetchall()
    }
    if (
        set(hourly) != set(range(24))
        or db.sql("select count(*) from rider_rates").fetchone()[0] != 24
    ):
        raise ValueError("Expected 24 unique hourly costs")
    first, last = db.sql("select launch_day,last_day from calendar_contract").fetchone()
    enabled = db.sql("select count(*) from stores where night_enabled").fetchone()[0]
    nights = enabled * ((last - first).days + 1)
    allocated = db.sql("select coalesce(sum(allocated_fixed),0) from order_economics").fetchone()[0]
    unallocated = db.sql("select coalesce(sum(unallocated),0) from store_nights").fetchone()[0]
    if allocated + unallocated != fixed * nights:
        raise ValueError("Allocated and empty-night costs do not reconcile")
    if db.sql("""select count(*) from store_nights n left join (
        select store_id,order_date,sum(allocated_fixed) as allocated
        from order_economics where band='Night' group by all
    ) d using(store_id,order_date) where coalesce(allocated,0)+n.unallocated<>n.fixed_cost""").fetchone()[
        0
    ]:
        raise ValueError("Store-night detail allocation mismatch")
    if db.sql("""select (select count(*) from delivered) <> count(*)
        or count(distinct order_id) <> count(*) from order_economics""").fetchone()[0]:
        raise ValueError("Pricing changed purchase grain")
    bridge = records(db, "select * from bridge order by band")
    for b in bridge:
        band = b["band"]
        count, gross, discount, fees, timely = db.execute(
            """
            select count(*),coalesce(sum(gross_gmv),0),coalesce(sum(discount),0),
                   coalesce(sum(delivery_fee),0),coalesce(countif(delivered_minutes<=promised_minutes),0)
            from delivered where post_launch and band=?""",
            [band],
        ).fetchone()
        refunds = db.execute(
            "select coalesce(sum(refunded_gmv),0) from refunds where post_launch and band=?", [band]
        ).fetchone()[0]
        volumes = db.execute(
            "select local_hour,count(*) from delivered where post_launch and band=? group by 1",
            [band],
        ).fetchall()
        rider = sum(hourly[h] * n for h, n in volumes)
        store_count = nights if band == "Night" else 0
        overhead = store_count * fixed
        revenue = margin * (gross - discount - refunds) + fees
        cash = margin * (gross - discount) + fees - refunds
        expected = dict(
            orders=count,
            gross_gmv=gross,
            net_gmv=gross - refunds,
            refunded_gmv=refunds,
            discounts=discount,
            fees=fees,
            on_time_orders=timely,
            rider_cost=rider,
            packaging_cost=pack * count,
            net_revenue=revenue,
            sensitivity_revenue=cash,
            fixed_cost=overhead,
            store_nights=store_count,
            variable_contribution=revenue - rider - pack * count,
            contribution=revenue - rider - pack * count - overhead,
            sensitivity_contribution=cash - rider - pack * count - overhead,
        )
        for name, value in expected.items():
            if b[name] != value:
                raise ValueError(f"{band} {name} mismatch: {b[name]} vs {value}")
    return bridge


def economics(db, output, reports, costs):
    price(db, costs)
    bridge = verify(db, costs)
    model(db, "users")
    save_table(db, output, "user_outcomes")
    for name in FACTS:
        save_table(db, output, name)
    dump(reports / "bridge.json", bridge)
    lines = [
        "# Financial bridge since launch",
        "",
        "INR unless counted. Costs and refund magnitudes are positive deductions. Values display two decimals. See bridge.json for exact components.",
        "",
        "| Measure | Day | Night |",
        "|---|---:|---:|",
    ]
    for name in bridge[0]:
        if name != "band":
            pattern = "," if name in ("orders", "on_time_orders", "store_nights") else ",.2f"
            cells = [format(row[name], pattern) for row in bridge]
            lines.append(f"| {name.replace('_', ' ')} | {' | '.join(cells)} |")
    lines += [
        "",
        "Unallocated cost is already included in fixed cost. Total contribution subtracts the full calendar expense.",
        "The primary model reduces the goods margin base by linked refunds. Sensitivity deducts the full refund from otherwise unchanged revenue. The cost notes leave goods cost recovery unspecified.",
        "",
    ]
    write(reports / "bridge.md", "\n".join(lines))
