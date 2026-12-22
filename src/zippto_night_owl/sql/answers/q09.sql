select band, refunded_gmv, gross_gmv, 100.0 * refunded_gmv / nullif(gross_gmv,0) as refund_pct
from bridge order by band;
