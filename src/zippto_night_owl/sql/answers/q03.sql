select coalesce(countif(band = 'Night'),0) as night_orders, count(*) as all_orders,
       100.0 * night_orders / nullif(all_orders,0) as night_pct
from delivered where post_launch;
