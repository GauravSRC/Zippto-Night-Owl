create table refunds as
select r.*, p.placed_ist, p.order_date, p.local_hour, p.band, p.post_launch, p.week_number,
       p.week_label, p.experiment_group
from refund_candidates r join purchases p on r.parent_id = p.order_id
order by r.source_row;

create table delivered as
with by_parent as (
    select parent_id, sum(refunded_gmv)::decimal(14,2) as refunded_gmv, count(*) as refund_count
    from refunds group by parent_id
)
select p.* exclude(first_day, launch_day, last_day),
       coalesce(r.refunded_gmv, 0) as refunded_gmv, coalesce(r.refund_count, 0) as refund_count
from purchases p left join by_parent r on r.parent_id = p.order_id
order by p.source_row;

create table store_calendar as
select store_id, city, d::date as order_date
from stores cross join calendar_contract,
     lateral generate_series(launch_day, last_day, interval 1 day) t(d)
where night_enabled order by store_id, order_date;

create table user_outcomes as
select a.customer_id, a.experiment_group, count(d.order_id) as orders,
       count(d.order_id) filter (d.band = 'Night') as night_orders,
       count(d.order_id) filter (d.band = 'Day') as day_orders,
       coalesce(sum(d.gross_gmv - d.refunded_gmv), 0) as net_gmv
from assignments a left join delivered d on a.customer_id = d.customer_id and d.post_launch
group by a.customer_id, a.experiment_group order by a.customer_id;

create table user_weeks as
with weeks as (
    select distinct date_trunc('week', order_date)::date as week_start from store_calendar
)
select a.customer_id, a.experiment_group, w.week_start, count(d.order_id) as orders,
       count(d.order_id) filter (d.band = 'Night') as night_orders
from assignments a cross join weeks w
left join delivered d on d.customer_id = a.customer_id and d.post_launch
                      and date_trunc('week', d.order_date) = w.week_start
group by all order by a.customer_id, w.week_start;
