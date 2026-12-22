with customers as (
    select customer_id, count(distinct order_id) as purchases
    from delivered where post_launch and band='Night' group by customer_id
)
select coalesce(countif(purchases >= 2),0) as repeat_buyers, count(*) as night_buyers,
       100.0 * repeat_buyers / nullif(night_buyers,0) as repeat_pct
from customers;
