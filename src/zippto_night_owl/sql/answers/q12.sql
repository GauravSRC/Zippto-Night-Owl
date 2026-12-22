with arms as (
    select experiment_group, sum(night_orders) as orders, count(*) as users,
           sum(night_orders) / nullif(count(*),0) as mean_orders
    from user_outcomes group by experiment_group
), comparison as (
    select max(orders) filter (experiment_group='free_delivery') as treatment_orders,
           max(users) filter (experiment_group='free_delivery') as treatment_users,
           max(mean_orders) filter (experiment_group='free_delivery') as treatment_mean,
           max(orders) filter (experiment_group='control') as control_orders,
           max(users) filter (experiment_group='control') as control_users,
           max(mean_orders) filter (experiment_group='control') as control_mean
    from arms
)
select *, 100.0 * (treatment_mean / nullif(control_mean,0) - 1) as lift_pct
from comparison;
