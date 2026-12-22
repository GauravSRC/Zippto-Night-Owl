with compared as (
    select city, contribution, orders, contribution / nullif(orders,0) as contribution_per_order
    from city_band where band='Night'
)
select *, case when contribution_per_order is null then 'No night orders'
               when contribution_per_order >= 0 then 'No city with negative contribution per night order'
               else 'Lowest night contribution per order' end as finding
from compared order by contribution_per_order nulls last, city limit 1;
