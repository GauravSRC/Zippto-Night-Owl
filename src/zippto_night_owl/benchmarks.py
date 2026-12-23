"""Retrospective whole-week forecast comparisons and verified joint draws."""

from datetime import timedelta
from hashlib import sha256

import numpy as np
import pandas as pd

from .config import END, LAUNCH
from .forecast import HORIZON, MODELS, SEED, develop, predict, simulate, summaries
from .review import read_json
from .storage import checksum, dump, write

METHODS = (*MODELS, "ridge", "poisson")
POOLED = "Pooled city-days"
TOTAL = "National daily"


def history(reports):
    df = pd.read_csv(reports / "daily_demand.csv", parse_dates=["order_date"])
    y = (
        df.pivot(index="order_date", columns="city", values="orders")
        .sort_index()
        .sort_index(axis=1)
    )
    if not y.index.equals(pd.date_range(LAUNCH, END)) or y.isna().any().any() or y.shape != (56, 4):
        raise ValueError("Require four complete post-launch city series")
    return list(y.columns), y.to_numpy(dtype=float)


def issue(series, n, horizon, method):
    """Fit and issue points using only observations strictly before the origin."""
    if n < 28 or n > len(series) or n % 7 or horizon not in (7, 14, 28):
        raise ValueError("Use complete historical weeks and a supported horizon")
    train = series[:n]
    if method in MODELS:
        return predict(train, method, horizon)
    size = train.shape[1]
    day = np.repeat(np.arange(n + horizon), size)
    city = np.tile(np.arange(size), n + horizon)
    time = (day - np.arange(n).mean()) / np.arange(n).std()
    design = np.column_stack(
        [np.ones(len(day)), np.eye(size)[city, 1:], np.eye(7)[day % 7, 1:], time]
    )
    y = train.ravel()
    x, future = design[: len(y)], design[len(y) :]
    if method == "ridge":
        penalty = np.eye(x.shape[1])
        penalty[0, 0] = 0
        point = np.maximum(0, future @ np.linalg.solve(x.T @ x + penalty, x.T @ y))
    elif method == "poisson":
        from statsmodels.genmod.families import Poisson
        from statsmodels.genmod.generalized_linear_model import GLM

        fit = GLM(y, x, family=Poisson()).fit()
        if not fit.converged:
            raise ValueError("Poisson did not converge")
        point = fit.predict(future)
    else:
        raise ValueError(method)
    return point.reshape(horizon, size)


def metrics(actual, error, scale):
    absolute = np.abs(error)
    return dict(
        n=int(error.size),
        mae=float(absolute.mean()),
        wape=float(100 * absolute.sum() / actual.sum()) if actual.sum() else None,
        rmse=float(np.sqrt((error**2).mean())),
        bias=float(error.mean()),
        mase=float((absolute / scale).mean()) if (scale > 0).all() else None,
    )


def rolling(cities, y):
    rows = []
    for h in (7, 14, 28):
        origins = list(range(28, len(y) - h + 1, 7))
        for method in METHODS:
            samples = {name: [] for name in [*cities, POOLED, TOTAL]}
            for n in origins:
                forecast = issue(y, n, h, method)
                actual = y[n : n + h]
                error = forecast - actual
                diffs = y[7:n] - y[: n - 7]
                scale = np.broadcast_to(np.abs(diffs).mean(axis=0), actual.shape)
                for i, city in enumerate(cities):
                    samples[city].append((actual[:, i], error[:, i], scale[:, i]))
                samples[POOLED].append((actual, error, scale))
                samples[TOTAL].append(
                    (
                        actual.sum(axis=1),
                        error.sum(axis=1),
                        np.full(h, np.abs(diffs.sum(axis=1)).mean()),
                    )
                )
            for name, values in samples.items():
                result = metrics(*(np.concatenate(part) for part in zip(*values, strict=True)))
                rows.append(
                    dict(horizon=h, origins=len(origins), model=method, scope=name, **result)
                )
    return pd.DataFrame(rows)


def interval_check(df):
    rows = []
    for name, part in [(POOLED, df[df.city != "All cities"]), *df.groupby("city")]:
        for level in (80, 95):
            low, high, y = part[f"low{level}"], part[f"high{level}"], part.actual
            width = high - low
            misses = (low - y).clip(lower=0) + (y - high).clip(lower=0)
            rows.append(
                dict(
                    scope=name,
                    nominal=level,
                    n=len(y),
                    hits=int((misses == 0).sum()),
                    coverage=100 * (misses == 0).mean(),
                    width=width.mean(),
                    interval_score=(width + 2 * misses / (1 - level / 100)).mean(),
                )
            )
    return pd.DataFrame(rows)


def joint(reports):
    cities, y = history(reports)
    meta = read_json(reports / "forecast.json")
    model, blocks, _ = develop(y[:28])
    point = predict(y, model, HORIZON)
    paths = simulate(point, blocks, SEED)
    dates = pd.date_range(END + timedelta(days=1), periods=HORIZON)
    if (model, len(paths), SEED) != (meta["winner"], meta["draws"], meta["seed"]):
        raise ValueError("Joint forecast identity changed")
    for name, days in (("daily", 1), ("weekly", 7), ("total", 28)):
        pd.testing.assert_frame_equal(
            summaries(cities, dates, point, paths, days),
            pd.read_csv(reports / f"forecast_{name}.csv"),
            check_exact=False,
            rtol=1e-12,
            atol=1e-10,
        )
    provenance = dict(
        model=model,
        cities=cities,
        dates=[str(d.date()) for d in dates],
        source_sha256=checksum(reports / "daily_demand.csv"),
        draws=len(paths),
        seed=SEED,
        method=meta["interval_method"],
        axes=["draw", "date", "city"],
        int32_le_sha256=sha256(paths.astype("<i4").tobytes()).hexdigest(),
    )
    return provenance, point, paths


def benchmark(reports):
    cities, y = history(reports)
    frame = rolling(cities, y)
    intervals = interval_check(pd.read_csv(reports / "forecast_backtest.csv"))
    for name, data in (("forecast_comparison", frame), ("interval_quality", intervals)):
        write(reports / f"{name}.csv", data.to_csv(index=False, lineterminator="\n"))
    dump(reports / "joint_paths.json", joint(reports)[0])
