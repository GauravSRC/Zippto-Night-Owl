from datetime import date
from pathlib import Path

import pytest
from test_economics import calculate as price_fixture

from zippto_night_owl.clean import model
from zippto_night_owl.metrics import Filters, calculate, details, overview
from zippto_night_owl.storage import prepared

OUT = Path(__file__).parents[1] / "artifacts"


def test_blank_night_retains_expense(build, rows):
    db = price_fixture(build(rows))
    model(db, "users")
    day = date(2026, 9, 28)
    costs = []
    for group in ("All", "free_delivery", "control"):
        t, _, _ = calculate(db, Filters("Bengaluru", "Night", day, day, group, "T"))
        assert t["orders"] == 0 and t["repeat_pct"] is None and t["contribution_per_order"] is None
        assert t["contribution"] == -t["fixed_cost"]
        costs.append(t["fixed_cost"])
        db.execute("drop table selected; drop table chosen_stores; drop table overhead")
    assert costs == [2300, 1150, 1150]


def test_invalid_ranges_and_limits():
    with pytest.raises(ValueError):
        Filters(band="dawn")
    with pytest.raises(ValueError):
        Filters(end=date(2026, 9, 1))
    with pytest.raises(ValueError):
        details("missing", Filters(), limit=101)


@pytest.mark.skipif(not (OUT / "reports/manifest.json").exists(), reason="Real artifacts")
def test_combo_query_and_group_conservation():
    args = dict(
        city="Mumbai", band="Night", store="SMUM00", start=date(2026, 10, 5), end=date(2026, 10, 18)
    )
    totals = [
        overview(OUT, filters=Filters(**args, group=g))[0]
        for g in ("All", "control", "free_delivery")
    ]
    both, c, t = totals
    for key in (
        "assigned_users",
        "orders",
        "contribution",
        "fixed_cost",
        "net_gmv",
        "gross_gmv",
        "on_time_orders",
    ):
        assert both[key] == c[key] + t[key]
    with prepared(OUT) as db:
        actual = db.sql("""select count(*),sum(gross_gmv)/count(*),100*countif(on_time)/count(*),
             count(distinct customer_id),sum(allocated_fixed)
             from order_economics where store_id='SMUM00' and band='Night' and experiment_group='control'
             and order_date between '2026-10-05' and '2026-10-18'""").fetchone()
        assert (c["orders"], c["aov"], c["on_time_pct"], c["customers"], c["fixed_cost"]) == actual
        assert (
            both["fixed_cost"]
            == db.sql("""select sum(fixed_cost) from store_nights where store_id='SMUM00'
            and order_date between '2026-10-05' and '2026-10-18'""").fetchone()[0]
        )
        purchases = db.sql("""select customer_id from order_economics where store_id='SMUM00'
           and band='Night' and order_date between '2026-10-05' and '2026-10-18'""").df()
        counts = purchases.customer_id.value_counts()
        assert both["repeat_pct"] == pytest.approx(100 * (counts >= 2).mean())
    assert len(details(OUT, Filters())) == 100
    assert details(OUT, Filters(), "no-such-id").empty
