create table survivors as
select order_id, min(source_row) as kept_row from normalized group by order_id;

create table duplicates as
select n.*, kept_row from normalized n join survivors using(order_id)
where n.source_row <> kept_row order by source_row;

create table events as
select n.*, a.experiment_group
from normalized n join survivors using(order_id)
left join assignments a using(customer_id)
where source_row = kept_row order by source_row;

create table purchases as
with placed as (
    select order_id, customer_id, store_id, rider_id, city, experiment_group,
           source_file, source_row, event_ist as placed_ist,
           event_ist::date as order_date, hour(event_ist) as local_hour,
           gmv as gross_gmv, discount, delivery_fee, promo_code,
           promised_minutes, delivered_minutes, delivered_minutes <= promised_minutes as on_time
    from events where status = 'DELIVERED' and not is_test
)
select *, case when local_hour < 4 then 'Night' else 'Day' end as band,
       order_date >= launch_day as post_launch,
       1 + (order_date - first_day) // 7 as week_number,
       case when order_date >= launch_day
            then 'Post-launch ' || (1 + (order_date - launch_day) // 7)
            else 'Pre-launch ' || (1 + (order_date - first_day) // 7) end as week_label
from placed cross join calendar_contract;

create table refund_candidates as
select order_id as refund_id, left(order_id, -2) as parent_id, event_ist as refund_ist,
       source_row, source_file, customer_id, rider_id, store_id, city, -gmv as refunded_gmv
from events where status = 'REFUNDED' and not is_test;
