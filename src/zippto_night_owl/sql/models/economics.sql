-- One row per delivered parent, even if fully refunded.
create table priced as
with revenue as (
    select d.*, gross_gmv - refunded_gmv as net_gmv,
           margin * (gross_gmv - discount - refunded_gmv) + delivery_fee as net_revenue,
           margin * (gross_gmv - discount) + delivery_fee - refunded_gmv as sensitivity_revenue,
           rider_cost, packaging_cost
    from delivered d join rider_rates using(local_hour) cross join rates
)
select *, net_revenue - rider_cost - packaging_cost as variable_contribution,
       sensitivity_revenue - rider_cost - packaging_cost as sensitivity_variable
from revenue;

-- Fixed expense is owned by the calendar, independent of demand.
create table store_nights as
with sold as (
    select store_id, order_date, count(*) as orders,
           sum(variable_contribution) as variable_contribution
    from priced where post_launch and band = 'Night' group by all
)
select c.*, coalesce(orders,0) as orders, fixed_cost,
       case when orders is null then fixed_cost else 0 end as unallocated,
       coalesce(variable_contribution,0) as variable_contribution,
       coalesce(variable_contribution,0) - fixed_cost as contribution
from store_calendar c left join sold using(store_id,order_date) cross join rates
order by c.store_id, c.order_date;

-- Distribute at 10^-8 INR for detail. Award indivisible residual units in ID order.
create table order_economics as
with shares as (
    select p.order_id, n.orders, (n.fixed_cost * 100000000)::bigint as units,
           row_number() over(partition by n.store_id,n.order_date order by p.order_id) as pos
    from priced p join store_nights n using(store_id,order_date)
    where p.band = 'Night'
), allocated as (
    select order_id, orders as allocation_denominator,
           ((units // orders) + (pos <= units % orders)::int) * 0.00000001 as allocated_fixed
    from shares
)
select p.*, a.allocation_denominator, coalesce(a.allocated_fixed,0) as allocated_fixed,
       p.variable_contribution - coalesce(a.allocated_fixed,0) as detail_contribution
from priced p left join allocated a using(order_id) order by p.source_row;
