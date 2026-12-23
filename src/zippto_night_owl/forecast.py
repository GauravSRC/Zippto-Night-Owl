"""Direct multi-step forecasts. Model choice and calibration see only development data."""

from time import perf_counter

import numpy as np
import pandas as pd

from .config import END, LAUNCH
from .storage import dump, save_table, write

MODELS = ("seasonal_naive", "weekday_mean", "damped_trend")
SEED = 20261223
DRAWS = 4000
HORIZON = 28
INTERVAL_METHOD = (
    "Joint signed weekly development errors plus independent count noise, equal variance weights"
)


def predict(train, model, horizon):
    if len(train) < 14 or len(train) % 7 or horizon % 7:
        raise ValueError("Use complete weeks and at least two training weeks")
    weeks = train.reshape(-1, 7, train.shape[1])
    if model == "seasonal_naive":
        return np.tile(weeks[-1], (horizon // 7, 1))
    if model == "weekday_mean":
        return np.tile(weeks[-3:].mean(axis=0), (horizon // 7, 1))
    if model != "damped_trend":
        raise ValueError("Unknown method")
    x = np.arange(len(weeks), dtype=float)
    x -= x.mean()
    slope = (x @ weeks.mean(axis=1)) / (x @ x)
    offsets = x[-1] + np.cumsum(0.8 ** np.arange(1, horizon // 7 + 1))
    trend = offsets[:, None, None] * slope
    return np.maximum(0, weeks.mean(axis=0) + trend).reshape(horizon, -1)


def develop(history):
    if len(history) != 28:
        raise ValueError("Selection requires only the first 28 days")
    errors = {}
    checks = []
    for model in MODELS:
        blocks = []
        for n in (14, 21):
            start = perf_counter()
            pred = predict(history[:n], model, 7)
            checks.append((model, n, pred, perf_counter() - start))
            blocks.append(history[n : n + 7] - pred)
        errors[model] = np.stack(blocks)
    winner = min(MODELS, key=lambda m: np.abs(errors[m]).mean())
    return winner, errors[winner], checks


def simulate(point, blocks, seed=SEED):
    rng = np.random.default_rng(seed)
    shape = (DRAWS, len(point) // 7)
    errors = blocks[rng.integers(len(blocks), size=shape)]
    signs = rng.choice([-1, 1], size=shape)
    shocks = (errors * signs[:, :, None, None]).reshape(DRAWS, *point.shape)
    noise = rng.normal(size=shocks.shape) * np.sqrt(point)
    return np.maximum(0, np.rint(point + (shocks + noise) / np.sqrt(2))).astype("int32")


def bounds(paths):
    return np.quantile(paths, [0.1, 0.9, 0.025, 0.975], axis=0, method="nearest")


def score(actual, point, paths=None):
    errors = np.abs(actual - point)
    total = float(actual.sum())
    result = dict(
        observations=int(actual.size),
        actual=total,
        absolute_error=float(errors.sum()),
        mae=float(errors.mean()),
        wape=100 * float(errors.sum()) / total if total else None,
    )
    if paths is not None:
        a, b, c, d = bounds(paths)
        for level, low, high in [(80, a, b), (95, c, d)]:
            covered = (low <= actual) & (actual <= high)
            result[f"inside_{level}"] = int(covered.sum())
            result[f"coverage_{level}"] = float(covered.mean())
    return result


def summaries(cities, dates, point, paths, days=1, actual=None):
    # Draws are summed before quantiles across both time and city.
    pred = point.reshape(-1, days, len(cities)).sum(axis=1)
    draws = paths.reshape(len(paths), -1, days, len(cities)).sum(axis=2)
    pred = np.column_stack([pred, pred.sum(axis=1)])
    draws = np.concatenate([draws, draws.sum(axis=2, keepdims=True)], axis=2)
    intervals = bounds(draws)
    if actual is not None:
        observed = actual.reshape(-1, days, len(cities)).sum(axis=1)
        observed = np.column_stack([observed, observed.sum(axis=1)])
    rows = []
    for i in range(len(pred)):
        for j, city in enumerate([*cities, "All cities"]):
            low, high, lo95, hi95 = map(int, intervals[:, i, j])
            row = dict(
                city=city,
                start=str(dates[i * days].date()),
                end=str(dates[(i + 1) * days - 1].date()),
                expected=float(pred[i, j]),
                low80=low,
                high80=high,
                low95=lo95,
                high95=hi95,
            )
            if actual is not None:
                row["actual"] = int(observed[i, j])
            rows.append(row)
    return pd.DataFrame(rows)


def demand(db, output):
    db.execute("""create table daily_demand as
        with calendar as (select distinct city,order_date from store_calendar),
        orders as (select city,order_date,count(*) as orders from delivered
            where band='Night' and post_launch group by all)
        select city,order_date,coalesce(orders,0) as orders
        from calendar left join orders using(city,order_date) order by order_date,city""")
    save_table(db, output, "daily_demand")
    daily = db.table("daily_demand").df()
    wide = daily.pivot(index="order_date", columns="city", values="orders").sort_index()
    if not (
        len(wide) == 56
        and not wide.isna().any().any()
        and np.array_equal(wide.index.date, pd.date_range(LAUNCH, END).date)
    ):
        raise ValueError("Incomplete post-launch demand calendar")
    return daily, wide


def forecast(db, output, reports):
    daily, wide = demand(db, output)
    cities = list(wide.columns)
    dates = wide.index
    y = wide.to_numpy(dtype=float)
    winner, blocks, checks = develop(y[:28])
    metrics = []
    forecasts = []

    def evaluate(model, n, pred, seconds, stage, paths=None):
        actual = y[n : n + len(pred)]
        meta = dict(
            stage=stage,
            model=model,
            train_days=n,
            train_start=str(dates[0].date()),
            train_end=str(dates[n - 1].date()),
            test_start=str(dates[n].date()),
            test_end=str(dates[n + len(pred) - 1].date()),
            horizon=len(pred),
            runtime_ms=1000 * seconds,
        )
        metrics.append(dict(**meta, scope="Pooled city-days", **score(actual, pred, paths)))
        if stage == "holdout":
            for j, city in enumerate(cities):
                metrics.append(
                    dict(
                        **meta,
                        scope=city,
                        **score(
                            actual[:, j], pred[:, j], None if paths is None else paths[:, :, j]
                        ),
                    )
                )
            metrics.append(
                dict(
                    **meta,
                    scope="National daily",
                    **score(
                        actual.sum(axis=1),
                        pred.sum(axis=1),
                        None if paths is None else paths.sum(axis=2),
                    ),
                )
            )
        for i in range(len(pred)):
            for j, city in enumerate(cities):
                forecasts.append(
                    dict(
                        stage=stage,
                        model=model,
                        city=city,
                        date=str(dates[n + i].date()),
                        expected=pred[i, j],
                        actual=int(actual[i, j]),
                    )
                )

    for check in checks:
        evaluate(*check, "development")
    for model in MODELS:
        start = perf_counter()
        pred = predict(y[:28], model, HORIZON)
        elapsed = perf_counter() - start
        paths = simulate(pred, blocks) if model == winner else None
        evaluate(model, 28, pred, elapsed, "holdout", paths)
        if model == winner:
            history = summaries(cities, dates[28:], pred, paths, actual=y[28:])
    future = pd.date_range(pd.Timestamp(END) + pd.Timedelta(days=1), periods=HORIZON)
    start = perf_counter()
    point = predict(y, winner, HORIZON)
    refit_ms = 1000 * (perf_counter() - start)
    paths = simulate(point, blocks)
    tables = {
        "daily_demand": daily,
        "forecast_backtest": history,
        "forecast_predictions": pd.DataFrame(forecasts),
        "forecast_metrics": pd.DataFrame(metrics),
    }
    for period, days in [("daily", 1), ("weekly", 7), ("total", 28)]:
        tables["forecast_" + period] = summaries(cities, future, point, paths, days)
    for name, frame in tables.items():
        write(reports / f"{name}.csv", frame.to_csv(index=False, lineterminator="\n"))
    selected = next(
        r
        for r in metrics
        if r["stage"] == "holdout" and r["scope"] == "Pooled city-days" and r["model"] == winner
    )
    meta = dict(
        as_of=END,
        from_date=future[0].date(),
        through=future[-1].date(),
        winner=winner,
        training_days=len(y),
        horizon=HORIZON,
        refit_ms=refit_ms,
        seed=SEED,
        draws=DRAWS,
        selection="Lowest pooled MAE at development days 14 and 21, seven-day horizons",
        assumptions="Observed assignment mix and night-store footprint continue",
        interval_method=INTERVAL_METHOD,
        calibration_end=dates[27].date(),
        holdout=selected,
    )
    dump(reports / "forecast.json", meta)
    lines = [
        "# Forecast as of 22 November 2026",
        "",
        f"Selected {winner} using the first four weeks. Forecast 23 November through 20 December under the observed policy mix and store footprint.",
        "",
        "## 28-day holdout · 26 October to 22 November",
        "",
        "All models trained 28 September–25 October. Metrics pool city-days. Runtime covers point estimation.",
        "",
        "| Model | MAE (orders) | WAPE | Runtime (ms) |",
        "|---|---:|---:|---:|",
    ]
    for r in metrics:
        if r["scope"] == "Pooled city-days" and r["stage"] == "holdout":
            pct = f"{r['wape']:.2f}%" if r["wape"] is not None else "Unavailable"
            lines.append(f"| {r['model']} | {r['mae']:.3f} | {pct} | {r['runtime_ms']:.3f} |")
    lines += [
        "",
        f"Empirical coverage was {selected['coverage_80']:.2%} at 80% and {selected['coverage_95']:.2%} at 95%. Two development error weeks and one correlated holdout provide limited calibration evidence.",
        "",
        INTERVAL_METHOD
        + ". Aggregate each of 4,000 simulated paths before computing quantiles. Refit on all 56 days.",
        "",
        "| City | 28-day expected orders | 80% range | 95% range |",
        "|---|---:|---:|---:|",
    ]
    for r in tables["forecast_total"].itertuples():
        lines.append(
            f"| {r.city} | {r.expected:,.1f} | {r.low80:,}–{r.high80:,} | {r.low95:,}–{r.high95:,} |"
        )
    write(reports / "forecast.md", "\n".join(lines) + "\n")
    return meta
