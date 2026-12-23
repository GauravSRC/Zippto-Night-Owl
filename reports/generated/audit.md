# Raw quality audit

Counts overlap. All records are included before deduplication or eligibility filtering.
Source rows count data records from 1, excluding the header. See audit.json for blanks by column and raw spellings.

| Input | Rows | Key | Extra keys |
|---|---:|---|---:|
| orders | 340,249 | order_id | 3,702 |
| customers | 42,000 | customer_id | 0 |
| stores | 28 | store_id | 0 |
| riders | 240 | rider_id | 0 |
| experiment_assignment | 42,000 | customer_id | 0 |
| cost_rider_by_hour | 24 | hour | 0 |

| Check | Rows | Example source rows |
|---|---:|---|
| raw_rows | 340,249 | 1, 2, 3 |
| utc_stamped | 102,224 | 1, 15, 17 |
| exact_extras | 1,133 | 2621, 11748, 13319 |
| order_id_extras | 3,702 | 1221, 2621, 3816 |
| variant_extras | 2,569 | 1221, 3816, 7745 |
| source_time_mismatch | 0 |  |
| missing_order_id | 0 |  |
| invalid_test_flag | 0 |  |
| test_rows | 917 | 734, 896, 1195 |
| unknown_status | 0 |  |
| refund_id_status_mismatch | 0 |  |
| unexpected_gmv_sign | 0 |  |
| no_promo | 280,899 | 1, 2, 3 |
| missing_duration_structural | 18,921 | 11, 58, 71 |
| missing_duration_delivered | 0 |  |
| gmv_above_3000_review | 15 | 4357, 10745, 29679 |
| duration_above_25_review | 4 | 96330, 143539, 185364 |

## Status and test flags

- CANCELLED with is_test=False accounts for 8,762 rows.
- CANCELLED with is_test=True accounts for 31 rows.
- DELIVERED with is_test=False accounts for 320,442 rows.
- DELIVERED with is_test=True accounts for 886 rows.
- REFUNDED with is_test=False accounts for 10,128 rows.

## Repeated IDs and timestamps

Exact duplicates compare every source field. Variant extras share an ID but differ in at least one raw field. The following key counts can overlap.

- 1,547 IDs have multiple created_at values.
- 1,794 IDs have multiple city values.
- 1,547 IDs have multiple source_system values.

Legacy timestamps must end in Z and app timestamps must be naive IST. UTC count uses the raw suffix.
Blank promo means no promo. Undelivered events can lack duration. Large amounts and long deliveries are review flags only.
Rider prices cover all 24 local hours exactly once. See manifest.json for checksums.

## City spellings

102,359 raw rows changed spelling. Counts include duplicates and tests. These corrections remove no records.

| Raw spelling | City | Raw rows | Changed |
|---|---|---:|---:|
| `'BLR'` | Bengaluru | 11,501 | 11,501.0 |
| `'Bangalore'` | Bengaluru | 11,578 | 11,578.0 |
| `'Bengaluru'` | Bengaluru | 80,300 | 0.0 |
| `'bengaluru '` | Bengaluru | 11,624 | 11,624.0 |
| `'Gurgaon'` | Gurugram | 9,228 | 9,228.0 |
| `'Gurugram'` | Gurugram | 42,640 | 0.0 |
| `'gurugram'` | Gurugram | 9,088 | 9,088.0 |
| `'Hyd'` | Hyderabad | 9,035 | 9,035.0 |
| `'Hyderabad'` | Hyderabad | 42,111 | 0.0 |
| `'hyderabad '` | Hyderabad | 9,041 | 9,041.0 |
| `'Bombay'` | Mumbai | 15,687 | 15,687.0 |
| `'Mumbai'` | Mumbai | 72,839 | 0.0 |
| `'mumbai'` | Mumbai | 15,577 | 15,577.0 |

### Clean delivered purchases

- Bengaluru — 107,135
- Gurugram — 56,772
- Hyderabad — 56,044
- Mumbai — 97,030
