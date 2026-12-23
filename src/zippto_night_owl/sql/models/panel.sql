-- Aggregate before crossing people with all operating weeks.
create or replace table user_weeks as
with weeks as (
    select distinct date_trunc('week',order_date)::date as week_start from store_calendar
), outcomes as (
    select customer_id,date_trunc('week',order_date)::date as week_start,
           count(*) filter (band='Night') as night_orders,
           count(*) filter (band='Day') as day_orders,
           count(*) as orders,
           sum(gross_gmv) filter (band='Night') as night_gross_gmv,
           sum(gross_gmv) filter (band='Day') as day_gross_gmv,
           sum(gross_gmv) as total_gross_gmv,
           sum(variable_contribution) filter (band='Night') as night_variable_contribution,
           sum(variable_contribution) filter (band='Day') as day_variable_contribution,
           sum(variable_contribution) as total_variable_contribution,
           sum(sensitivity_variable) filter (band='Night') as night_sensitivity_variable,
           sum(sensitivity_variable) filter (band='Day') as day_sensitivity_variable,
           sum(sensitivity_variable) as total_sensitivity_variable
    from order_economics where post_launch group by customer_id,week_start
)
select a.customer_id,a.experiment_group,w.week_start,
       dense_rank() over(order by w.week_start) as week,
       (coalesce(o.night_orders,0)>0)::int as converted,
       coalesce(o.night_orders,0) as night_orders,
       coalesce(o.day_orders,0) as day_orders,
       coalesce(o.orders,0) as orders,
       coalesce(o.night_gross_gmv,0) as night_gross_gmv,
       coalesce(o.day_gross_gmv,0) as day_gross_gmv,
       coalesce(o.total_gross_gmv,0) as total_gross_gmv,
       coalesce(o.night_variable_contribution,0) as night_variable_contribution,
       coalesce(o.day_variable_contribution,0) as day_variable_contribution,
       coalesce(o.total_variable_contribution,0) as total_variable_contribution,
       coalesce(o.night_sensitivity_variable,0) as night_sensitivity_variable,
       coalesce(o.day_sensitivity_variable,0) as day_sensitivity_variable,
       coalesce(o.total_sensitivity_variable,0) as total_sensitivity_variable
from assignments a cross join weeks w
left join outcomes o using(customer_id,week_start)
order by a.customer_id,week;
