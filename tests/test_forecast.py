import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

from zippto_night_owl.forecast import (
    MODELS,
    demand,
    develop,
    predict,
    score,
    simulate,
    summaries,
)

REPORTS = Path(__file__).parents[1] / "app_data" / "reports"


def test_origins_and_zero_demand(tmp_path):
    with duckdb.connect() as db:
        db.execute("""create table store_calendar as
        select 'X' as city,d::date order_date from range(
            date '2026-09-28',date '2026-11-23', interval '1 day') t(d)""")
        db.execute("""create table delivered as select * from (values
            ('X', date '2026-09-27','Night',false),
            ('X', date '2026-09-28','Day',true),
            ('X', date '2026-09-29','Night',true),
            ('X', date '2026-11-23','Night',true)
        ) t(city,order_date,band,post_launch)""")
        _, panel = demand(db, tmp_path)
    assert panel.shape == (56, 1) and panel.X.sum() == 1 and panel.X.iloc[1] == 1
    assert score(np.zeros((7, 1)), np.ones((7, 1)))["wape"] is None
    series = np.arange(28, dtype=float).reshape(28, 1)
    _, _, checks = develop(series)
    assert len(checks) == 6
    for model, origin, pred, _ in checks:
        assert origin in (14, 21)
        np.testing.assert_array_equal(pred, predict(series[:origin], model, 7))
    with pytest.raises(ValueError, match="28 days"):
        develop(np.zeros((56, 1)))
    for m, offset in [("seasonal_naive", 21), ("weekday_mean", 14)]:
        np.testing.assert_array_equal(
            predict(series, m, 28)[:, 0], np.tile(np.arange(7) + offset, 4)
        )


def test_paths_and_aggregate_uncertainty():
    point = np.full((7, 2), 4.0)
    paths = simulate(point, np.full((2, 7, 2), 11.0))
    np.testing.assert_array_equal(paths, simulate(point, np.full((2, 7, 2), 11.0)))
    assert np.issubdtype(paths.dtype, np.integer) and paths.min() == 0
    opposed = np.array([[[0, 8]] * 7, [[8, 0]] * 7])
    result = summaries(["A", "B"], pd.date_range("2026-11-23", periods=7), point, opposed, 7)
    assert result.low95.tolist() == [0, 0, 56]
    assert result.high95.tolist() == [56, 56, 56]


def test_published_forecast_and_holdout():
    def read(name):
        return pd.read_csv(REPORTS / f"{name}.csv")

    meta = json.loads((REPORTS / "forecast.json").read_text())
    y = read("daily_demand").pivot(index="order_date", columns="city", values="orders")
    assert y.shape == (56, 4) and y.sum().sum() == 29343
    assert y.index[[0, -1]].tolist() == ["2026-09-28", "2026-11-22"]
    train = y.to_numpy()[:28].astype(float)
    winner, blocks, _ = develop(train)
    assert winner == meta["winner"]
    scores = read("forecast_metrics")
    pooled = scores[(scores.scope == "Pooled city-days") & (scores.stage == "holdout")]
    assert set(pooled.model) == set(MODELS)
    for r in pooled.itertuples():
        assert (r.train_end, r.test_start, r.test_end, r.horizon) == (
            "2026-10-25",
            "2026-10-26",
            "2026-11-22",
            28,
        )
        estimates = predict(train, r.model, 28)
        actual = y.to_numpy()[28:]
        result = score(
            actual, estimates, simulate(estimates, blocks) if r.model == winner else None
        )
        for key, value in result.items():
            assert getattr(r, key) == pytest.approx(value)
    backtest = read("forecast_backtest")
    assert set(backtest.start) == set(y.index[28:])
    daily = read("forecast_daily")
    dates = pd.date_range("2026-11-23", periods=28)
    assert daily.start.unique().tolist() == dates.strftime("%Y-%m-%d").tolist()
    for table, rows in [(daily, 28), (read("forecast_weekly"), 4), (read("forecast_total"), 1)]:
        assert len(table) == 5 * rows and not table.duplicated(["city", "start"]).any()
        assert (table.low95 >= 0).all()
        assert (
            (table[["low95", "low80", "high80", "high95"]].diff(axis=1).iloc[:, 1:] >= 0)
            .all()
            .all()
        )
        city_sums = table[table.city != "All cities"].groupby("start").expected.sum()
        np.testing.assert_allclose(city_sums, table[table.city == "All cities"].expected)
        pd.testing.assert_series_equal(
            table.groupby("city").expected.sum(), daily.groupby("city").expected.sum()
        )
    future = daily[daily.city != "All cities"].pivot(
        index="start", columns="city", values="expected"
    )
    np.testing.assert_allclose(future, predict(y.to_numpy(dtype=float), winner, 28))
