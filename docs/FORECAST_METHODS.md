# Forecast as of 22 November 2026

## Target and window

Predict delivered non-test night purchases for each city on 23 November–20 December 2026, assuming the same enabled stores and experimental policy mix. The city × date calendar starts at launch and ends on 22 November. A missing purchase on an operating day is zero demand. Prelaunch closure and later refund events supply no training days. A different policy or footprint would require a separate scenario.

## Locked comparison

Use a common Monday origin for all cities. Restrict development to 28 September–25 October. Predict seven days after the first 14 and 21 days. Choose one method across cities by pooled mean absolute error over the two seven-day tests. Resolve ties in the following order.

1. Seasonal naive repeats the last complete week for every horizon.
2. Recent weekday mean averages up to the last three observations of the corresponding weekday.
3. Damped trend fits least squares to city weekly means, centers the weekday profile around its overall mean and adds a weekly trend. Extrapolate the fitted last level with geometric damping 0.8 per step, with no parameter search. Clip negative predictions to zero.

Lock the selection and error simulation before scoring 26 October–22 November once. Use exactly the first four weeks to predict all four held-out weeks at one origin. Compare all candidates on that holdout, retaining the development winner even if its ranking changes. Refit the winner on all eight weeks for delivery. Points are expected counts, so retain fractions for coherent sums.

MAE is total absolute error divided by city-day observations. WAPE is 100 times total absolute error divided by total actual purchases and is unavailable if that sum is zero. National daily errors are computed after summing cities. Runtime is wall-clock time for the model calculation and varies by machine.

## Predictive uncertainty

Use 4,000 joint simulations with seed 20261223. Each future week samples one complete seven-day matrix of development forecast errors, shared across all cities. Give the whole matrix a random sign to center the shock. Combine that shock with independent Gaussian count noise of variance equal to the forecast, scaling both by 1/√2. This fixes a 50:50 variance blend of the empirical second moment and a Poisson variance proxy to temper the instability of only two blocks. Round draws to nonnegative integers. Use equal-tailed empirical quantiles at 80% and 95%. Sum each simulated path across cities and dates before taking aggregate quantiles.

Both the holdout and delivered intervals use only the two development error blocks for calibration. The held-out observations never set interval widths. Coverage counts actuals inside inclusive limits. The small, correlated sample, possible nonstationarity, symmetric shocks and independent week draws limit calibration. These intervals are conditional scenarios under the observed policy mix, with no evidence for year-end holidays or policy changes.

## Results for v1.1

The recent weekday mean won with development MAE 10.85, compared with 11.39 for seasonal naive and 11.57 for damped trend. On the single 28-day test it achieved city-day MAE 10.65 and WAPE 8.35%. Repeating the last week gave 12.05 and 9.45%. Damped trend gave 11.94 and 9.37%. Coverage was 88 of 112 at 80% and 102 of 112 at 95%. A single month does not establish future calibration.

The expected four-city total was 14,322.7 night orders. The 80% range is 13,927–14,692 and the 95% range is 13,744–14,893. See the [forecast](../reports/generated/forecast.md), [per-origin errors and timings](../reports/generated/forecast_metrics.csv), [held-out intervals](../reports/generated/forecast_backtest.csv), [candidate predictions](../reports/generated/forecast_predictions.csv) and [selection record](../reports/generated/forecast.json). Reruns retain the locked design. Wall-clock measurements and resulting file hashes can vary.

## Release 21

See the [extended methods and results](FORECAST_EXTENSION.md) and [evaluation card](EVALUATION.md).
