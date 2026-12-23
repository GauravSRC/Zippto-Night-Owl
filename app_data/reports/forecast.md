# Forecast as of 22 November 2026

Selected weekday_mean using the first four weeks. Forecast 23 November through 20 December under the observed policy mix and store footprint.

## 28-day holdout · 26 October to 22 November

All models trained 28 September–25 October. Metrics pool city-days. Runtime covers point estimation.

| Model | MAE (orders) | WAPE | Runtime (ms) |
|---|---:|---:|---:|
| seasonal_naive | 12.054 | 9.45% | 0.014 |
| weekday_mean | 10.649 | 8.35% | 0.017 |
| damped_trend | 11.941 | 9.37% | 0.129 |

Empirical coverage was 78.57% at 80% and 91.07% at 95%. Two development error weeks and one correlated holdout provide limited calibration evidence.

Joint signed weekly development errors plus independent count noise, equal variance weights. Aggregate each of 4,000 simulated paths before computing quantiles. Refit on all 56 days.

| City | 28-day expected orders | 80% range | 95% range |
|---|---:|---:|---:|
| Bengaluru | 4,818.7 | 4,650–4,978 | 4,568–5,061 |
| Gurugram | 2,580.0 | 2,524–2,638 | 2,494–2,664 |
| Hyderabad | 2,449.3 | 2,356–2,540 | 2,313–2,587 |
| Mumbai | 4,474.7 | 4,332–4,614 | 4,265–4,681 |
| All cities | 14,322.7 | 13,927–14,692 | 13,744–14,893 |
