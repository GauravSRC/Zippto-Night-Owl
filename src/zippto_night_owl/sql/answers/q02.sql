select rank() over(order by sum(net_gmv) desc) as city_rank,
       city, sum(gross_gmv) as gross_gmv, sum(refunded_gmv) as refunded_gmv,
       sum(net_gmv) as net_gmv
from city_band group by city order by city_rank, city;
