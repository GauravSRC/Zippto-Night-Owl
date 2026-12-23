from decimal import Decimal as D
from pathlib import Path

import numpy as np
import pytest

from zippto_night_owl.benchmarks import joint
from zippto_night_owl.outlook import calendar, distribution, project_cities, scenario
from zippto_night_owl.scenarios import inputs


def test_calendar_and_independent_accounting():
    root = Path("app_data")
    stores = inputs(root)
    meta, point, paths = joint(root / "reports")
    exposure = calendar(stores, meta["dates"])
    assert len(exposure) == 448 and exposure.fixed_cost.sum() == 1030400
    assert not exposure.duplicated(["store_id", "night"]).any()
    assert exposure.night.min() == "2026-11-23" and exposure.night.max() == "2026-12-20"
    cities = meta["cities"]
    for cash in (True, False):
        result = project_cities(stores, exposure, cities, point, paths, cash)
        assert result["fixed"] == 1030400
        assert scenario(result["cities"], 0, 30) == -1030400
        assert scenario(result["cities"], 1, 10) == pytest.approx(
            result["contribution"] + 10 * point.sum()
        )
        total = D(-1030400)
        for i, city in enumerate(cities):
            group = [r for r in stores if r["city"] == city]
            total += (
                D(str(point[:, i].sum()))
                * sum(r["cash_inr" if cash else "primary_inr"] for r in group)
                / sum(r["orders"] for r in group)
            )
        assert float(total) == pytest.approx(result["contribution"], abs=1e-6)
        assert result["contribution"] == pytest.approx(-517948.89 if cash else -373629.45, abs=0.01)
        if not cash:
            assert [r["threshold"] for r in result["cities"]] == [5544, 5744, 5467, 5715]
            assert result["pooled"]["threshold"] == 22465


def test_dependency_and_unreachable_threshold():
    # Perfectly offsetting cities have a constant total, unlike marginal endpoints.
    paths = np.array([[[1, 9]], [[9, 1]]])
    result = distribution(paths, [2, 2], 11)
    assert result["low95"] == result["high95"] == 9
    for unit in (0, -1):
        stores = [
            dict(
                store_id="a",
                city="X",
                nights=1,
                orders=1,
                primary_inr=unit,
                cash_inr=unit,
                fixed_cost=5,
            )
        ]
        rows = project_cities(
            stores,
            calendar(stores, ["2026-11-23"]),
            ["X"],
            np.zeros((1, 1)),
            np.zeros((2, 1, 1)),
            False,
        )
        assert rows["cities"][0]["threshold"] is None and rows["contribution"] == -5
