# Analysis contract

The observation calendar runs Monday 3 August to Sunday 22 November 2026. Weeks start on Monday. Launch is inclusive at midnight on 28 September in Asia/Kolkata. Local hours 0 through 3 are Night. At 04:00 Day begins. Convert Z-stamped legacy UTC events once and localize naive app time as IST.

- Q10 and Q11 inspect all raw event rows. Report identical extra records separately from repeated order IDs. Verify that canonical business fields agree before removing duplicates.
- Q1 counts unique delivered non-test purchases over 16 weeks. Use original purchase cohorts since launch for the other operating questions. Link negative REFUNDED events by terminal -R. Later refunds change the purchase's economics and never extend operating coverage.
- Q2 ranks gross purchase GMV less linked refund magnitude by city. Q3 divides night purchases by all purchases. Q4 divides gross GMV by purchases. Q5 divides deliveries within or equal to promise by purchases.
- Q6 divides aggregate contribution by purchases. Q7 seeks the lowest night value by city. Charge hourly rider and packaging once per purchase and fixed cost once per enabled store per post-launch date, including empty nights. Day carries no fixed night cost.
- Q8 divides customers with at least two distinct night purchases by customers with any. Q9 divides linked refund magnitude by gross GMV.
- Q12 divides night purchases by all assigned users in each arm, including inactive users. Relative lift is 100 times (treatment mean / control mean minus one). This descriptive estimate alone establishes neither experimental validity nor significance.

Use pooled numerators and denominators. Zero denominators give unavailable ratios. Report shares as percentages. Retain fixed-precision INR components until presentation.

## Event reconciliation

The raw Parquet tables keep original strings and record order. The city dictionary trims and case-folds Bangalore, BLR and Bengaluru to Bengaluru, Bombay and Mumbai to Mumbai, Gurgaon and Gurugram to Gurugram, and Hyd and Hyderabad to Hyderabad. Every event must agree with store and rider geography. Validate customers and assignments one-to-one. The raw test records use C_TEST_QA outside the customer dimension. Record their count and exempt only test rows from customer geography checks.

Compare each ID on instant, canonical city, status, identifiers, monetary fields, promotion, timing and test flag. Choose the first source record only after agreement. See duplicates.parquet for removed rows and survivor references. Conflicts stop the build and write quarantine.parquet. Fix the upstream discrepancy before rebuilding. A run without a manifest is incomplete.

The [waterfall](../reports/generated/waterfall.csv) removes repeated records, test events and cancellations in order, then routes refunds to a separate ledger. The [coverage checks](../reports/generated/cleaning.json) count later refunds by event date. The ledger contains both refund time and original placement cohorts. The delivered table joins a single refund total per parent. Each assigned customer has one post-launch outcome and one row per post-launch Monday in user_weeks.parquet, including zero-order periods.

## Accounting assumptions

The supplied sheet defines revenue before refund treatment. It does not specify whether goods cost is recoverable after a refund. The primary model assumes recovery in proportion to refunded GMV. A separate full-cash sensitivity assumes no recovery. Neither convention has been confirmed against an official answer key.

```text
refunded_gmv = -sum(linked negative GMV)
net_gmv = gross_gmv - refunded_gmv
net_revenue = margin * (net_gmv - discount) + delivery_fee
sensitivity_revenue = margin * (gross_gmv - discount) + delivery_fee - refunded_gmv
variable_contribution = net_revenue - hourly_rider_cost - packaging
contribution = sum(variable_contribution) - sum(applicable store-night expenses)
contribution_per_order = contribution / delivered purchases
```

For sensitivity, replace net revenue with sensitivity revenue and leave all expenses unchanged. Preserve original fees and discounts. Price each delivered parent once at its local placement hour. The supplied v1.1 files give 22% margin, INR 7 packaging and INR 2,300 per enabled store-night. The 24-row rider lookup gives INR 58 at hours 0–3, 42 at 4–5 and 22–23, and 34 otherwise. All rates come from the files.

Q6 and Q7 use the independent calendar expense, including empty nights. Day receives no overhead. For detail only, divide each occupied night across its orders in units of INR 0.00000001. Assign remaining units in ascending order ID order so the exact sum is conserved. Empty nights retain the whole amount in unallocated. Shared costs are descriptive accounting. No expense is ascribed to treatment assignment. Hour bands here are Day and Night.

DuckDB stores purchase amounts at scale 2, rates at scale 4 and revenue at scale 6. Use exact sums before division. Only final ratios use floating point. The bridge displays two decimals and the answer review shows up to six. Machine-readable summaries preserve exact component strings and unrounded ratios. A second calculation uses Python Decimal, hourly counts, the raw rates, refund ledger and date count to verify the day and night totals against pooled city results.

## Explorer scope

Inclusive IST dates filter the original order and the independent enabled-store calendar. Day has no night expense. For both arms combined subtract every applicable calendar expense. When one assignment group is selected, sum the original exact detail shares for occupied nights and assign half of any empty-night charge to each group using the 50:50 design. A zero-order cell can still have negative contribution. An unavailable rate means its denominator is zero. Night service was closed before launch.

Repeat rate counts distinct buyers with at least two selected orders divided by those with at least one over the full selection. AOV and on-time percentages use all selected delivered parents. The assigned count represents all customers in the selected city or store's city and arm, once each, including inactive users. Stores have no dedicated assignment population. Prelaunch assignment labels refer to later assignment. Detail searches return the latest 100 matching orders at most. They do not filter the totals. Assignment effects and Q1–Q12 retain fixed populations regardless of explorer controls.

## Conditional night economics

Scenarios cover both arms and all 56 post-launch dates. Start with the independent calendar for the selected enabled stores, then join sales. Compare each level separately. City and store detail each sum to the same total. The fixed footprint and observed mix stay constant.

For observed orders N, calendar nights S, variable INR V under the selected refund rule, demand multiplier m, incremental fee f, additional rider expense r and fixed INR c per night, expected contribution is m × (V + N × (f − r)) − c × S. Multiply existing revenue only through volume. Apply the fee increment exactly once. For positive v = V/N + f − r, divide c × S by v and round up for the pooled integer threshold. Divide the expected threshold by S before rounding for a uniform store-night threshold. The latter is illustrative because local margins differ. Zero orders leave unit economics unknown and preserve expense. A nonpositive margin cannot cover positive fixed expense through volume.

The default volume gap is conditional on constant unit economics. The experiment supplies no price elasticity curve, store closure counterfactual or guarantee that demand can grow at that margin. The full-cash switch changes both the displayed baseline and the scenario.

## Release 21

See the [extended methods and results](OUTLOOK.md) and [evaluation card](EVALUATION.md).
