select band, gross_gmv, orders, gross_gmv / nullif(orders,0) as aov
from bridge order by band;
