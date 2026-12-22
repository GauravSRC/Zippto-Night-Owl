# Twelve SQL answers

Rates pool the counts shown. Undefined ratios display as unavailable. Decimal INR values are stored as exact strings in JSON. SQL paths are relative to the installed package.

## Q1. How many **delivered orders** are there after cleaning (all 16 weeks)?

Delivered purchases, all 16 weeks · orders

Unique non-test parents only.

| delivered_orders |
|---|
| 316,981 |

<details><summary>sql/answers/q01.sql</summary>

```sql
select count(*) as delivered_orders from delivered;
```

</details>

## Q2. What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · INR

Net GMV subtracts linked refunds. Rank descending.

| city_rank | city | gross_gmv | refunded_gmv | net_gmv |
|---|---|---|---|---|
| 1 | Bengaluru | 32,768,928.7 | 645,156.96 | 32,123,771.74 |
| 2 | Mumbai | 29,750,190 | 586,162.51 | 29,164,027.49 |
| 3 | Gurugram | 17,351,666.92 | 334,294.26 | 17,017,372.66 |
| 4 | Hyderabad | 17,133,019.82 | 317,167.3 | 16,815,852.52 |

<details><summary>sql/answers/q02.sql</summary>

```sql
select rank() over(order by sum(net_gmv) desc) as city_rank,
       city, sum(gross_gmv) as gross_gmv, sum(refunded_gmv) as refunded_gmv,
       sum(net_gmv) as net_gmv
from city_band group by city order by city_rank, city;
```

</details>

## Q3. What **share of orders** since launch are night orders (%)?

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · % of orders

Midnight inclusive to 04:00 exclusive.

| night_orders | all_orders | night_pct |
|---|---|---|
| 29,343 | 173,726 | 16.890391 |

<details><summary>sql/answers/q03.sql</summary>

```sql
select coalesce(countif(band = 'Night'),0) as night_orders, count(*) as all_orders,
       100.0 * night_orders / nullif(all_orders,0) as night_pct
from delivered where post_launch;
```

</details>

## Q4. What is the **average order value** (GMV) of night orders and of day orders since launch?

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · INR/order

Use gross GMV before discounts and refunds.

| band | gross_gmv | orders | aov |
|---|---|---|---|
| Day | 83,063,651.18 | 144,383 | 575.300771 |
| Night | 13,940,154.26 | 29,343 | 475.075972 |

<details><summary>sql/answers/q04.sql</summary>

```sql
select band, gross_gmv, orders, gross_gmv / nullif(orders,0) as aov
from bridge order by band;
```

</details>

## Q5. What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · % of orders

Delivered minutes at or below each order's promise.

| band | on_time_orders | orders | on_time_pct |
|---|---|---|---|
| Day | 96,136 | 144,383 | 66.584016 |
| Night | 23,566 | 29,343 | 80.31217 |

<details><summary>sql/answers/q05.sql</summary>

```sql
select band, on_time_orders, orders, 100.0 * on_time_orders / nullif(orders,0) as on_time_pct
from bridge order by band;
```

</details>

## Q6. What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · INR/order

Refunds reduce the goods margin base. Night includes every enabled store-night.

| band | contribution | orders | contribution_per_order |
|---|---|---|---|
| Day | 13,699,481.5542 | 144,383 | 94.882926 |
| Night | -714,893.0512 | 29,343 | -24.363325 |

<details><summary>sql/answers/q06.sql</summary>

```sql
select band, contribution, orders, contribution / nullif(orders,0) as contribution_per_order
from bridge order by band;
```

</details>

## Q7. Which **city** has the most negative contribution margin per night order?

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · INR/night order

Use the primary contribution rule and full city night costs. Exclude undefined ratios when ranking.

| city | contribution | orders | contribution_per_order | finding |
|---|---|---|---|---|
| Hyderabad | -276,700.4164 | 5,061 | -54.673072 | Lowest night contribution per order |

<details><summary>sql/answers/q07.sql</summary>

```sql
with compared as (
    select city, contribution, orders, contribution / nullif(orders,0) as contribution_per_order
    from city_band where band='Night'
)
select *, case when contribution_per_order is null then 'No night orders'
               when contribution_per_order >= 0 then 'No city with negative contribution per night order'
               else 'Lowest night contribution per order' end as finding
from compared order by contribution_per_order nulls last, city limit 1;
```

</details>

## Q8. What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · % of night buyers

Two or more distinct night purchases among customers with at least one.

| repeat_buyers | night_buyers | repeat_pct |
|---|---|---|
| 7,687 | 8,968 | 85.715879 |

<details><summary>sql/answers/q08.sql</summary>

```sql
with customers as (
    select customer_id, count(distinct order_id) as purchases
    from delivered where post_launch and band='Night' group by customer_id
)
select coalesce(countif(purchases >= 2),0) as repeat_buyers, count(*) as night_buyers,
       100.0 * repeat_buyers / nullif(night_buyers,0) as repeat_pct
from customers;
```

</details>

## Q9. What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?

Delivered since launch by original placement (28 Sep–22 Nov 2026 IST) · % of gross GMV

Positive magnitude of all linked refunds, including later events.

| band | refunded_gmv | gross_gmv | refund_pct |
|---|---|---|---|
| Day | 1,503,782.75 | 83,063,651.18 | 1.810398 |
| Night | 378,998.28 | 13,940,154.26 | 2.718752 |

<details><summary>sql/answers/q09.sql</summary>

```sql
select band, refunded_gmv, gross_gmv, 100.0 * refunded_gmv / nullif(gross_gmv,0) as refund_pct
from bridge order by band;
```

</details>

## Q10. How many **duplicate order rows** did you remove?

All raw orders.csv records before exclusions · extra rows

Repeated business IDs after checking canonical equivalence.

| duplicate_extras |
|---|
| 3,702 |

<details><summary>sql/answers/q10.sql</summary>

```sql
select affected_rows as duplicate_extras from issues where issue='order_id_extras';
```

</details>

## Q11. How many **raw rows** have timestamps stamped in UTC?

All raw orders.csv records before exclusions · rows

Count the raw Z suffix before deduplication.

| utc_rows |
|---|
| 102,224 |

<details><summary>sql/answers/q11.sql</summary>

```sql
select affected_rows as utc_rows from issues where issue='utc_stamped';
```

</details>

## Q12. Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?

All assigned users, night purchases since launch · orders/user and % lift

Free delivery vs control, including zero-order users. Point estimate only. A zero control mean yields null lift.

| treatment_orders | treatment_users | treatment_mean | control_orders | control_users | control_mean | lift_pct |
|---|---|---|---|---|---|---|
| 15,754 | 21,098 | 0.746706 | 13,589 | 20,902 | 0.650129 | 14.854998 |

<details><summary>sql/answers/q12.sql</summary>

```sql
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
```

</details>
