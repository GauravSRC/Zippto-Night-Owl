# Retrospective forecast protocol

Frozen reference at [12eb24c](https://github.com/GauravSRC/Zippto-Night-Owl/blob/12eb24c/app_data/reports/forecast_metrics.csv). Training covers 28 September through 25 October. Test covers 26 October through 22 November. We have already seen this month. The following comparisons were specified before scoring the new methods.

| Existing model | City-day MAE | WAPE | Four-city daily MAE | WAPE |
|---|---:|---:|---:|---:|
| Seasonal naive | 12.053571 | 9.453782% | 20.857143 | 4.089636% |
| Latest three matching weekdays | 10.648810 | 8.352007% | 23.071429 | 4.523810% |
| Damped trend | 11.940733 | 9.365281% | 27.492233 | 5.390634% |

Use only 56 days of delivered night orders. Earlier closed nights provide no comparable observations. Use Monday starts, expanding whole-week histories of at least 28 days and complete horizons. Seven days has four origins, 14 has three and 28 has one. Forecast every day directly from its training prefix. Two-week targets overlap. The errors share histories, cities and calendar shocks. They cannot be treated as independent months.

Keep all three original methods. Add one pooled Ridge with penalty 1 on slopes and one pooled Poisson GLM with log link. Both use an intercept, city and weekday indicators, and a linear day index standardized inside each training window. Use Monday and the first alphabetical city as reference levels. No lagged targets, interactions, tuning or future covariates. Ridge predictions have a floor of zero. These small CPU models test pooling and count scaling without spending the short sample on a search.

Primary comparison uses pooled city-day MAE. Report each city and daily sums across cities separately. Assess 7, 14 and 28 days separately. Stack identical forecast rows within each horizon. MAE, RMSE and mean signed bias use orders per day at the stated level. Positive bias means overforecasting. WAPE is 100 times summed absolute error divided by summed actual orders. Seasonal MASE averages each absolute error divided by the mean absolute seven-day change of its own training series at that origin. For combined totals compute changes after aggregation. Undefined scales and denominators give blank metrics. A marginal retrospective gain alone cannot justify switching. Retain the development winner pending independent future observations.

Check the original 28-day intervals without changing calibration. For a central interval [L,U] with miscoverage α, score width plus 2/α times distance outside the interval, averaged over observations. Smaller scores are better. Report inclusive hit counts and mean width. Two historical development weeks inform the signed blocks. Keep the existing independent count noise. For subsequent financial analysis regenerate the same seeded joint paths and check every published time aggregation before use. There are no actuals for 23 November through 20 December in the supplied data.

## Results

| City-day MAE | 7 days, n=112 | 14 days, n=168 | 28 days, n=112 |
|---|---:|---:|---:|
| Seasonal naive | 11.464 | 11.417 | 12.054 |
| Weekday mean | 9.318 | 10.067 | 10.649 |
| Damped trend | 10.117 | 11.121 | 11.941 |
| Ridge | 9.632 | 10.558 | 11.964 |
| Poisson | 9.586 | 10.462 | 11.616 |

Keep the weekday mean. Its 28-day MAE was 11.65% below seasonal naive on city-days. On combined daily totals seasonal naive led at 7 and 28 days, and the weekday mean led at 14. Both regressions underforecast by over eight orders per city-day at 28 days. Use city error for local staffing and check the separate [aggregate metrics](../reports/generated/forecast_comparison.csv) for network planning.

The original 80% and 95% ranges covered 88/112 and 102/112 city-days. Average widths were 32.73 and 46.16 orders, with interval scores of 51.30 and 76.52 respectively. Each level has a different miss penalty. [Interval detail](../reports/generated/interval_quality.csv) and [path provenance](../reports/generated/joint_paths.json) are exported alongside the point forecasts.
