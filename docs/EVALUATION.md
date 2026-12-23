# Evaluation card

## Analytical and engineering checks

The immutable source manifest covers nine files. After the duplicate, refund-parent and time-zone checks there are 316,981 delivered purchases. Night operating accounts reconcile 29,343 orders and 896 store-nights including zero-order exposure. All 12 fixed queries replay against the compact projection. This is an internal consistency check. Independent hand, Decimal, synthetic, leakage, UI and publication tests supplement it. [Verification details](VERIFICATION.md) distinguish public checks from the two integrations requiring private artifacts.

## Historical forecast and retrospective challengers

| Pooled MAE in orders | 7 days | 14 days | 28 days |
|---|---:|---:|---:|
| Weekly origins | 4 | 3 | 1 |
| Scored city-days | 112 | 168 | 112 |
| Seasonal naive | 11.464 | 11.417 | 12.054 |
| Weekday mean | 9.318 | 10.067 | 10.649 |
| Damped trend | 10.117 | 11.121 | 11.941 |
| Ridge | 9.632 | 10.558 | 11.964 |
| Poisson | 9.586 | 10.462 | 11.616 |

On the previously inspected 28-day test, weekday mean cut pooled MAE 11.65% versus seasonal naive. WAPE was 8.35% versus 9.45%. For four-city daily totals, MAE was 23.07 versus 20.86. The original conditional ranges covered 88/112 at 80% and 102/112 at 95%. Keep the weekday mean for city planning. Short, correlated histories cannot validate performance for the future horizon. [Methods, width, proper scores and full breakdown](FORECAST_EXTENSION.md).

## Assistant interpretation

These are AI-assisted synthetic questions and the first paired scores. The original is 12eb24c. The released validator subsequently restored “since launch”, checked by a separate mock regression. Direct labeled routes passed 38/38 numerical and evidence checks. The mock provider comparison was 18/30 to 29/30 on development and 19/30 to 29/30 on the separate evaluation set. Mocks intentionally include omitted filters.

The first live gemini-3.5-flash-lite comparison was **21/30 original and 26/30 candidate**. Coverage went from 16/18 to 15/18, correct numbers given interpretation from 14/14 to 15/15 and appropriate declines from 7/12 to 11/12. The original clarification message merged two decline types. All cases ran. Of 53 fresh attempts, one original write was lost locally and two candidate calls had provider errors. Seven version-specific decisions were local, with no cache hits. Across 26 timed calls per version, original median/p95 were 6.90/48.57 seconds and candidate 6.80/22.60 seconds. Local load affected these times. The unscored retest of the corrected date phrase used a mock.

[Case IDs, errors, latency and assumptions](ROUTING_STUDY.md) · [Machine-readable scores](../reports/generated/assistant_evaluation.json) · [Trials](../evaluation/results)

## Conditional operating outlook

As of 22 November, 14,322.7 expected deliveries for 23 November through 20 December yield −₹373,629 after ₹1,030,400 of expense across 448 store-nights. The 95% demand-only range is −₹400,230 to −₹347,349 under primary accounting. Full-cash refunds yield −₹517,949. At the historical mix the pooled break-even is 22,465 whole orders. At forecast volume the primary shortfall is ₹26.09 per order. Hold city margins fixed and treat incremental fees as hypothetical. [Outlook and assumptions](OUTLOOK.md).

## Exploratory robustness

Across 42,000 assignees, the eight-week total variable INR contrast moved from −₹7.75 to −₹7.37 with baseline adjustment. Its standard error fell from ₹3.154 to ₹2.591. Night orders changed by +0.09658 raw and +0.09651 adjusted per assigned user. No interaction survived Holm across the four new tests. [Methods and next experiment](ROBUSTNESS.md).

Keep paid delivery as the reference. Test a capped partial discount with a predeclared contribution hurdle and service and refund guardrails. Evaluate changes in operating hours separately. No measured task score establishes an official ranking.
