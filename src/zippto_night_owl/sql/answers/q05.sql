select band, on_time_orders, orders, 100.0 * on_time_orders / nullif(orders,0) as on_time_pct
from bridge order by band;
