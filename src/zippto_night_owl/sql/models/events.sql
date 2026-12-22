-- Convert legacy UTC to the same instant type as localized app time.
create table normalized as
with parsed as (
    select source_file, source_row, source_system, order_id, customer_id, store_id, rider_id,
           o.city as raw_city, m.canonical as city, created_at,
           case when source_system = 'legacy_pos' and ends_with(created_at, 'Z')
                     then try_cast(created_at as timestamptz)
                when source_system = 'app' and not ends_with(created_at, 'Z')
                     then try_cast(created_at as timestamp) at time zone 'Asia/Kolkata'
           end as instant,
           status, is_test::boolean as is_test,
           gmv::decimal(14,2) as gmv, discount::decimal(14,2) as discount,
           delivery_fee::decimal(14,2) as delivery_fee,
           coalesce(nullif(promo_code, ''), 'no promo') as promo_code,
           promised_minutes::decimal(8,2) as promised_minutes,
           nullif(delivered_minutes, '')::decimal(8,2) as delivered_minutes
    from raw_orders o left join city_names m on lower(trim(o.city)) = m.alias
)
select *, instant at time zone 'Asia/Kolkata' as event_ist from parsed;

-- Check agreement on all business fields before choosing a survivor.
create table conflicts as
select order_id from normalized
group by order_id
having count(distinct (instant, city, status, customer_id, store_id, rider_id, gmv,
                       discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test)) > 1;
