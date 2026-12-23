"""Night scenarios retain every eligible store-night and the observed product mix."""

from decimal import Decimal as D
from math import ceil

from .economics import records
from .metrics import Filters, scope
from .storage import prepared


def by_store(db, filters):
    if filters.band != "Night" or filters.group != "All":
        raise ValueError("Scenarios cover both arms at night")
    scope(db, filters)
    return records(
        db,
        """
        with calendar as (
          select city,store_id,count(*) as nights,sum(fixed_cost) as fixed_cost
          from store_nights join chosen_stores using(store_id,city)
          where order_date between ? and ? group by all),
        sales as (
          select city,store_id,count(*) as orders,sum(variable_contribution) as primary_inr,
            sum(sensitivity_variable) as cash_inr from selected group by all)
        select city,store_id,nights,fixed_cost,coalesce(orders,0) as orders,
          coalesce(primary_inr,0) as primary_inr,coalesce(cash_inr,0) as cash_inr
        from calendar left join sales using(city,store_id) order by city,store_id
    """,
        [filters.start, filters.end],
    )


def inputs(root):
    with prepared(root, ("stores", "store_nights", "order_economics")) as db:
        return by_store(db, Filters(band="Night"))


def pool(rows):
    return {
        k: sum((D(row[k]) for row in rows), D(0))
        for k in ("orders", "nights", "fixed_cost", "primary_inr", "cash_inr")
    }


def project(base, *, cash=False, multiplier=1, fee=0, rider=0, fixed=None):
    """Additional fees and rider expenses apply once to each projected delivery."""
    multiplier, fee, rider = (D(str(x)) for x in (multiplier, fee, rider))
    if fixed is not None:
        fixed = D(str(fixed))
    if any(not x.is_finite() for x in (multiplier, fee, rider, fixed) if x is not None):
        raise ValueError("Inputs must be finite")
    if multiplier < 0 or fee < 0 or (fixed is not None and fixed < 0):
        raise ValueError("Demand, fee increments and night expense must be nonnegative")
    n, days = D(base["orders"]), D(base["nights"])
    cost = D(base["fixed_cost"]) if fixed is None else fixed * days
    if days <= 0:
        raise ValueError("Choose at least one enabled store-night")
    qty = n * multiplier
    # Scale total variable INR before any division to conserve exact baseline money.
    variable = (D(base["cash_inr" if cash else "primary_inr"]) + n * (fee - rider)) * multiplier
    margin = D(base["cash_inr" if cash else "primary_inr"]) / n + fee - rider if n else None
    contribution = variable - cost
    target = cost / margin if margin is not None and margin > 0 else None
    if cost == 0 and margin is not None and margin >= 0:
        target = D(0)
    rate = target / days if target is not None else None
    return dict(
        orders=qty,
        store_nights=days,
        orders_per_night=qty / days,
        unit=margin,
        fixed=cost,
        fixed_per_night=cost / days,
        variable=variable,
        contribution=contribution,
        per_order=contribution / qty if qty else None,
        target=target,
        threshold=ceil(target) if target is not None else None,
        required_rate=rate,
        integer_rate=ceil(rate) if rate is not None else None,
        volume_gap_pct=100 * (target / n - 1) if target is not None and n else None,
    )


def compare(rows, city="All cities", store="All stores", **settings):
    chosen = [
        r
        for r in rows
        if (city == "All cities" or r["city"] == city)
        and (store == "All stores" or r["store_id"] == store)
    ]
    base = pool(chosen)
    actual = project(base, cash=settings.get("cash", False))
    simulated = project(base, **settings)
    details = []
    for key in ("city", "store_id"):
        for value in sorted({r[key] for r in chosen}):
            data = pool([r for r in chosen if r[key] == value])
            baseline = project(data, cash=settings.get("cash", False))
            scenario = project(data, **settings)
            details.append(
                {
                    "Level": "City" if key == "city" else "Store",
                    "Area": value,
                    "Orders": baseline["orders"],
                    "Store-nights": baseline["store_nights"],
                    "Baseline INR": baseline["contribution"],
                    "Scenario INR": scenario["contribution"],
                    "Scenario orders/night": scenario["orders_per_night"],
                    "Required/night": scenario["required_rate"],
                }
            )
    return actual, simulated, details
