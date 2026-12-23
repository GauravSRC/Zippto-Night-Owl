-- Keep all randomized customers, including nonbuyers. Count only delivered parents.
create or replace table user_outcomes as
with people as (
    select customer_id, experiment_group, city, assigned_at,
           assigned_at - signup_date as signup_age
    from assignments join customers using(customer_id)
), totals as (
    select p.customer_id, p.experiment_group, p.city, p.assigned_at, p.signup_age,
           count(o.order_id) filter (not post_launch and band='Day') as pre_orders,
           coalesce(sum(gross_gmv) filter (not post_launch and band='Day'),0) as pre_gmv,
           count(o.order_id) filter (post_launch) as orders,
           count(o.order_id) filter (post_launch and band='Night') as night_orders,
           count(o.order_id) filter (post_launch and band='Day') as day_orders,
           coalesce(sum(net_gmv) filter(post_launch),0) as net_gmv,
           coalesce(sum(gross_gmv) filter(post_launch and band='Night'),0) as night_gross_gmv,
           coalesce(sum(refunded_gmv) filter(post_launch and band='Night'),0) as night_refunded_gmv,
           coalesce(sum(discount) filter(post_launch and band='Night'),0) as night_discount,
           coalesce(sum(delivery_fee) filter(post_launch and band='Night'),0) as night_delivery_fee,
           coalesce(sum(variable_contribution) filter(post_launch and band='Night'),0) as night_variable_contribution,
           coalesce(sum(sensitivity_variable) filter(post_launch and band='Night'),0) as night_sensitivity_variable,
           coalesce(sum(gross_gmv) filter(post_launch and band='Day'),0) as day_gross_gmv,
           coalesce(sum(refunded_gmv) filter(post_launch and band='Day'),0) as day_refunded_gmv,
           coalesce(sum(discount) filter(post_launch and band='Day'),0) as day_discount,
           coalesce(sum(delivery_fee) filter(post_launch and band='Day'),0) as day_delivery_fee,
           coalesce(sum(variable_contribution) filter(post_launch and band='Day'),0) as day_variable_contribution,
           coalesce(sum(sensitivity_variable) filter(post_launch and band='Day'),0) as day_sensitivity_variable,
           coalesce(sum(gross_gmv) filter(post_launch),0) as total_gross_gmv,
           coalesce(sum(refunded_gmv) filter(post_launch),0) as total_refunded_gmv,
           coalesce(sum(discount) filter(post_launch),0) as total_discount,
           coalesce(sum(delivery_fee) filter(post_launch),0) as total_delivery_fee,
           coalesce(sum(variable_contribution) filter(post_launch),0) as total_variable_contribution,
           coalesce(sum(sensitivity_variable) filter(post_launch),0) as total_sensitivity_variable
    from people p left join order_economics o using(customer_id)
    group by p.customer_id,p.experiment_group,p.city,p.assigned_at,p.signup_age
)
select *, (night_orders>0)::int as converted, (pre_orders>0)::int as pre_active
from totals order by customer_id;
