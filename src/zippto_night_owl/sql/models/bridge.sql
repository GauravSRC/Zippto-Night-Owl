-- Sum variable economics and fixed expenses independently before joining.
create table city_band as
with scope as (
    select distinct city, band from stores cross join (values ('Day'),('Night')) b(band)
), sales as (
    select city, band, count(*) as orders, countif(on_time) as on_time_orders,
           sum(gross_gmv) as gross_gmv, sum(refunded_gmv) as refunded_gmv,
           sum(net_gmv) as net_gmv, sum(discount) as discounts, sum(delivery_fee) as fees,
           sum(net_revenue) as net_revenue, sum(sensitivity_revenue) as sensitivity_revenue,
           sum(rider_cost) as rider_cost, sum(packaging_cost) as packaging_cost,
           sum(variable_contribution) as variable_contribution,
           sum(sensitivity_variable) as sensitivity_variable
    from order_economics where post_launch group by all
), overhead as (
    select city, 'Night' as band, sum(fixed_cost) as fixed_cost,
           sum(unallocated) as unallocated, count(*) as store_nights
    from store_nights group by city
), pooled as (
    select city,band,coalesce(orders,0) as orders,coalesce(on_time_orders,0) as on_time_orders,
           coalesce(gross_gmv,0) as gross_gmv,coalesce(refunded_gmv,0) as refunded_gmv,
           coalesce(net_gmv,0) as net_gmv,coalesce(discounts,0) as discounts,coalesce(fees,0) as fees,
           coalesce(net_revenue,0) as net_revenue,coalesce(sensitivity_revenue,0) as sensitivity_revenue,
           coalesce(rider_cost,0) as rider_cost,coalesce(packaging_cost,0) as packaging_cost,
           coalesce(variable_contribution,0) as variable_contribution,
           coalesce(sensitivity_variable,0) as sensitivity_variable,
           coalesce(fixed_cost,0) as fixed_cost,coalesce(unallocated,0) as unallocated,
           coalesce(store_nights,0) as store_nights
    from scope left join sales using(city,band) left join overhead using(city,band)
)
select *, variable_contribution - fixed_cost as contribution,
       sensitivity_variable - fixed_cost as sensitivity_contribution
from pooled order by city, band;

create table bridge as
select band, sum(columns(* exclude(city,band))) as "\0" from city_band group by band order by band;
