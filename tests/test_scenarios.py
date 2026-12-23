from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from test_economics import calculate as fixture_prices

from zippto_night_owl.metrics import Filters, overview
from zippto_night_owl.scenarios import by_store, compare, inputs, pool, project

ROOT = Path(__file__).parents[1]
DATA = ROOT / "app_data"


def test_defaults_and_local_aggregation():
    rows = inputs(DATA)
    t = overview(DATA, band="Night")[0]
    for cash in [True, False]:
        b, s, d = compare(rows, cash=cash, fixed=2300)
        assert b == s
        assert s["contribution"] == t["sensitivity_contribution" if cash else "contribution"]
        assert s["store_nights"] == 896 and s["orders"] == 29343
        for level in ("City", "Store"):
            assert sum(r["Scenario INR"] for r in d if r["Level"] == level) == s["contribution"]
    assert float(b["required_rate"]) == pytest.approx(50.1438, abs=0.0001)
    assert b["integer_rate"] == 51
    t = overview(DATA, filters=Filters("Mumbai", "Night", store="SMUM00"))[0]
    b, s, _ = compare(rows, "Mumbai", "SMUM00", fee=3, rider=-1, multiplier=1.5, fixed=2000)
    assert b["contribution"] == t["contribution"]
    assert s["variable"] == (t["variable_contribution"] + t["orders"] * 4) * D("1.5")
    assert s["fixed"] == 2000 * b["store_nights"]


def test_zero_demand_and_margins(build, rows):
    day = date(2026, 9, 28)
    empty = pool(
        by_store(fixture_prices(build(rows)), Filters("Bengaluru", "Night", day, day, store="T"))
    )
    p = project(empty)
    assert p["contribution"] == -2300 and p["target"] is None and p["per_order"] is None
    base = dict(empty, orders=2, primary_inr=20)
    assert project(base, multiplier=0)["per_order"] is None
    assert project(base, fee=3)["contribution"] == -2274
    assert project(base, rider=10)["required_rate"] is None
    assert project(base, rider=11)["threshold"] is None
    assert project(base, fixed=0)["threshold"] == 0
    assert project(base, fixed=21)["threshold"] == 3
    with pytest.raises(ValueError):
        project(base, multiplier=-1)


def test_scenario_controls(monkeypatch):
    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(DATA))
    page = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=50).run()
    page.button_group(key="section").set_value("Scenarios").run()
    assert not page.exception and page.metric[0].value == page.metric[1].value == "-714,893.05"
    page.slider(key="sim_fee").set_value(10).run()
    assert page.metric[1].value == "-421,463.05"
    page.radio(key="sim_cash").set_value("Full cash").run()
    assert page.metric[0].value == "-1,010,511.71"
    page.selectbox(key="sim_city").select("Mumbai").run()
    page.selectbox(key="sim_store").select("SMUM00").run()
    assert not page.exception and len(page.dataframe[1].value) == 2
    page.button[0].click().run()
    assert page.metric[1].value == "-714,893.05"
