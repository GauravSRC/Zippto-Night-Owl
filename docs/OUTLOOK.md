# Four weeks of night operations

Use the 22 November information set for 23 November through 20 December. The model forecasts delivered purchases at the existing policy and footprint. For each city, divide historical variable INR by delivered night orders across both arms over 28 September through 22 November. Hold that margin constant in each scenario. Under primary accounting refunds reduce the goods margin base. Full cash deducts the entire refund without goods-cost recovery.

The [future calendar](../reports/generated/future_calendar.csv) crosses the 16 enabled stores in the historical expense ledger with each of 28 new dates. Each store retains its recorded nightly rate. That yields 448 store-nights at INR 2,300 or INR 1,030,400, even at zero orders. The historical scenario controls use a separate eight-week calendar. Closing a store would require assumptions about avoidable costs and substitution that we have no evidence to estimate.

| Primary | Forecast orders | Variable INR/order | Required whole orders | Operating INR |
|---|---:|---:|---:|---:|
| Bengaluru | 4,818.7 | 46.47 | 5,544 | −33,679 |
| Mumbai | 4,474.7 | 45.08 | 5,715 | −55,892 |
| Gurugram | 2,580.0 | 44.85 | 5,744 | −141,883 |
| Hyderabad | 2,449.3 | 47.12 | 5,467 | −142,175 |

At 14,322.7 orders the city-specific projection yields INR 656,771 variable and −373,629 operating. Full cash yields INR 512,451 variable and −517,949 operating. Holding historical pooled unit economics instead gives −373,447 primary and break-even at 22,464.426 expected orders, or 22,465 whole orders. Applying the historical sales mix to incremental orders permits cross-subsidy. Requiring every city to cover its own expenses gives a different threshold.

For each of 4,000 joint paths sum orders times each city's unit margin across dates and cities, then deduct future expense once. Verify all daily, weekly and four-week demand summaries and the [seeded array digest](../reports/generated/joint_paths.json). Take nearest simulated quantiles only after aggregation. Central 95% demand-only operating ranges are −400,230 to −347,349 primary and −538,722 to −497,396 full cash. Zero of 4,000 simulated paths reached break-even under either set of assumptions. The two-week error library and fixed margins limit these ranges. They cannot rule out profitability or measure its real-world probability.

At unchanged forecast volume, closing the primary gap would require INR 26.09 additional net revenue or variable-cost savings per order, versus INR 36.16 full cash. The [grid](../reports/generated/outlook.json) changes volumes and adds a hypothetical incremental fee once to each delivered order. Existing fees are already in unit margins. This is accounting sensitivity with no estimate of price response. Test changes before extending service.
