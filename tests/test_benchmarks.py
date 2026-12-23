from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from zippto_night_owl.benchmarks import (
    METHODS,
    POOLED,
    TOTAL,
    history,
    interval_check,
    issue,
    joint,
    metrics,
    rolling,
)

ROOT = Path("app_data/reports")


def test_future_cannot_change_issued_paths():
    _, y = history(ROOT)
    for model in METHODS:
        for n in (28, 35, 42, 49):
            altered = y.copy()
            altered[n:] = 1000000
            h = 56 - n if n != 35 else 14
            np.testing.assert_allclose(issue(altered, n, h, model), issue(y, n, h, model))


def test_aligned_origins_and_frozen_holdout():
    df = rolling(*history(ROOT))
    assert df.groupby("horizon").origins.unique().map(list).to_dict() == {7: [4], 14: [3], 28: [1]}
    assert len(df) == 3 * 6 * len(METHODS)
    assert df.groupby(["horizon", "scope"]).n.nunique().max() == 1
    hist = pd.read_csv(ROOT / "forecast_metrics.csv").query("stage=='holdout'")
    check = df[df.horizon == 28].merge(hist, on=["model", "scope"], validate="1:1")
    assert len(check) == 18
    for field in ("mae", "wape"):
        np.testing.assert_allclose(check[field + "_x"], check[field + "_y"])
    assert (
        df[df.scope == TOTAL].n == df[df.scope == TOTAL].horizon * df[df.scope == TOTAL].origins
    ).all()
    assert metrics(np.zeros(1), np.ones(1), np.zeros(1)) == dict(
        n=1, mae=1, wape=None, bias=1, rmse=1, mase=None
    )
    result = metrics(np.array([3, 2]), np.array([1, -2]), np.array([2, 4]))
    assert result["bias"] == -0.5 and result["mase"] == 0.5


def test_proper_score_and_path_provenance():
    data = pd.read_csv(ROOT / "forecast_backtest.csv")
    table = interval_check(data)
    assert list(table[table.scope == POOLED].hits) == [88, 102]
    toy = pd.DataFrame([dict(city="Example", actual=0, low80=1, high80=4, low95=0, high95=5)])
    assert interval_check(toy).interval_score.iloc[0] == pytest.approx(13)
    meta, point, paths = joint(ROOT)
    assert paths.shape == (4000, 28, 4) and point.shape == (28, 4)
    assert meta == joint(ROOT)[0]
