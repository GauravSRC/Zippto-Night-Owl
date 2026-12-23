"""Exploratory selections over delivered parents and an independent expense calendar."""

from dataclasses import dataclass
from datetime import date, timedelta

from .config import END, LAUNCH, START
from .economics import records
from .storage import prepared

MAX_DETAILS = 100
PERIODS = {
    "Since launch": (LAUNCH, END),
    "All 16 weeks": (START, END),
    "Prelaunch": (START, LAUNCH - timedelta(days=1)),
}
for i in range(16):
    monday = START + timedelta(weeks=i)
    label = ("Prelaunch" if monday < LAUNCH else "Post-launch") + f" W{i % 8 + 1} · {monday:%d %b}"
    PERIODS[label] = (monday, monday + timedelta(days=6))


@dataclass(frozen=True)
class Filters:
    city: str = "All cities"
    band: str = "All"
    start: date = LAUNCH
    end: date = END
    group: str = "All"
    store: str = "All stores"

    def __post_init__(self):
        if not START <= self.start <= self.end <= END:
            raise ValueError("Select dates within the observation calendar")
        if self.band not in ("All", "Night", "Day") or self.group not in (
            "All",
            "control",
            "free_delivery",
        ):
            raise ValueError("Unknown hour band or assignment group")
        if not self.city or not self.store:
            raise ValueError("City and store must be specified")


def scope(db, f):
    db.execute(
        """create temp table chosen_stores as
        select store_id,city from stores where (?='All cities' or city=?)
        and (?='All stores' or store_id=?)""",
        [f.city, f.city, f.store, f.store],
    )
    db.execute(
        """create temp table selected as
        select o.* from order_economics o join chosen_stores using(store_id,city)
        where order_date between ? and ? and (?='All' or band=?)
          and (?='All' or experiment_group=?)""",
        [f.start, f.end, f.band, f.band, f.group, f.group],
    )


def calculate(db, f):
    scope(db, f)
    # Group shares were fixed before filtering. Split empty nights equally by design.
    db.execute(
        """create temp table overhead as
        with shares as (
            select store_id,order_date,sum(allocated_fixed) as portion
            from selected where band='Night' group by all
        )
        select n.store_id,n.city,n.order_date,'Night' as band,
               case when ?='All' then n.fixed_cost
                    else coalesce(portion,0)+n.unallocated*0.5 end as fixed_cost
        from store_nights n join chosen_stores using(store_id,city)
        left join shares using(store_id,order_date)
        where n.order_date between ? and ? and ?<>'Day'""",
        [f.group, f.start, f.end, f.band],
    )
    total = records(
        db,
        """
        with buyers as (select customer_id,count(*) as n from selected group by customer_id),
        repeat_stats as (select count(*) as customers,count(*) filter(n>=2) as repeat_buyers from buyers),
        eligible as (select count(*) as assigned_users from user_outcomes
            where city in (select city from chosen_stores) and (?='All' or experiment_group=?)),
        costs as (select count(*) as store_nights,coalesce(sum(fixed_cost),0) as fixed_cost from overhead),
        sales as (select count(*) as orders,count(*) filter(on_time) as on_time_orders,
            coalesce(sum(gross_gmv),0) as gross_gmv,coalesce(sum(net_gmv),0) as net_gmv,
            coalesce(sum(refunded_gmv),0) as refunded_gmv,coalesce(sum(discount),0) as discounts,
            coalesce(sum(delivery_fee),0) as fees,coalesce(sum(net_revenue),0) as net_revenue,
            coalesce(sum(rider_cost),0) as rider_cost,coalesce(sum(packaging_cost),0) as packaging_cost,
            coalesce(sum(variable_contribution),0) as variable_contribution,
            coalesce(sum(sensitivity_variable),0) as sensitivity_variable from selected)
        select *,variable_contribution-fixed_cost as contribution,
            sensitivity_variable-fixed_cost as sensitivity_contribution,
            gross_gmv/nullif(orders,0) as aov,contribution/nullif(orders,0) as contribution_per_order,
            100.0*on_time_orders/nullif(orders,0) as on_time_pct,
            100.0*repeat_buyers/nullif(customers,0) as repeat_pct
        from sales cross join costs cross join repeat_stats cross join eligible""",
        [f.group, f.group],
    )[0]
    groups = {}
    for key in ("city", "band", "store_id"):
        groups[key] = db.sql(f"""with sales as (
            select {key},count(*) as orders,sum(gross_gmv) as gross_gmv,sum(net_gmv) as net_gmv,
                   sum(variable_contribution) as variable,countif(on_time) as timely
            from selected group by {key}
        ), costs as (select {key},sum(fixed_cost) as fixed from overhead group by {key})
        select {key},coalesce(orders,0) as orders,coalesce(gross_gmv,0) as gross_gmv,
               coalesce(net_gmv,0) as net_gmv,coalesce(variable,0)-coalesce(fixed,0) as contribution,
               contribution/nullif(orders,0) as contribution_per_order,
               100.0*timely/nullif(orders,0) as on_time_pct
        from sales full join costs using({key}) order by {key}""").df()
    weekly = db.execute(
        """with weeks as (
        select distinct date_trunc('week',d)::date as monday from generate_series(?::date,?::date,interval 1 day) t(d)
    ), bands as (select * from (values ('Day'),('Night')) t(band) where ?='All' or band=?)
    select monday,b.band,count(s.order_id) as orders from weeks cross join bands b
    left join selected s on date_trunc('week',s.order_date)=monday and s.band=b.band
    where b.band='Day' or monday>=?
    group by all order by all""",
        [f.start, f.end, f.band, f.band, LAUNCH],
    ).df()
    return total, groups, weekly


def overview(root, city="All cities", band="All", *, filters=None):
    with prepared(root, ("stores", "user_outcomes", "order_economics", "store_nights")) as db:
        return calculate(db, filters or Filters(city, band))


def details(root, filters, term="", limit=MAX_DETAILS):
    if not 1 <= limit <= MAX_DETAILS:
        raise ValueError("Detail limit must be between 1 and 100")
    with prepared(root, ("stores", "order_economics")) as db:
        scope(db, filters)
        return db.execute(
            """select order_id,order_date,store_id,city,band,experiment_group,
                   gross_gmv,refunded_gmv,net_gmv,delivery_fee,on_time,
                   variable_contribution,allocated_fixed,variable_contribution-allocated_fixed as contribution
              from selected where contains(lower(order_id),lower(?))
              order by order_date desc,order_id limit ?""",
            [term, limit],
        ).df()
