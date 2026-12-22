select band, contribution, orders, contribution / nullif(orders,0) as contribution_per_order
from bridge order by band;
