from decimal import Decimal as D

import pandas as pd
import pytest

from zippto_night_owl.answers import query
from zippto_night_owl.audit import RATE_KEYS
from zippto_night_owl.economics import price, records, verify


def calculate(db, fixed="2300"):
    costs = dict(zip(RATE_KEYS, ["0.22", "7", fixed], strict=True))
    db.register(
        "raw_cost_rider_by_hour",
        pd.DataFrame(
            {
                "hour": list(range(24)),
                "rider_cost_per_order": [58] * 4 + [42] * 2 + [34] * 16 + [42] * 2,
            }
        ),
    )
    price(db, costs)
    verify(db, costs)
    return db


def answer(db, n):
    return records(db, query(n)[1])


def test_refund_and_cost_bridge(build, rows):
    db = calculate(build(rows))
    assert db.sql("""select net_gmv,net_revenue,sensitivity_revenue,rider_cost,
        packaging_cost,variable_contribution,allocated_fixed from order_economics
        where order_id='1'""").fetchone() == (60, 16, D("-15.2"), 58, 7, -49, 1150)
    assert db.sql(
        "select local_hour,rider_cost,on_time from order_economics order by local_hour"
    ).fetchall() == [(0, 58, True), (3, 58, False), (4, 42, True), (23, 42, True)]
    assert db.sql(
        "select orders,unallocated,contribution from store_nights where store_id='T'"
    ).fetchone() == (0, 2300, -2300)
    # -49 and -40.2 in variable contribution, then two store-nights for two orders.
    assert answer(db, 6)[1]["contribution_per_order"] == pytest.approx(-2344.6)
    assert answer(db, 5)[1]["on_time_pct"] == 50
    assert answer(db, 8)[0]["repeat_pct"] == 100
    assert answer(db, 9)[1]["refund_pct"] == 20
    assert answer(db, 12)[0]["lift_pct"] is None


def test_full_refund_weighting_and_unequal_arms(build, rows):
    rows[4]["gmv"] = "-100"
    rows.append(dict(rows[2], order_id="7", store_id="T", customer_id="B", gmv="400"))
    db = calculate(build(rows))
    assert db.sql(
        "select net_gmv,net_revenue,sensitivity_revenue from order_economics where order_id='1'"
    ).fetchone() == (0, D("2.8"), D("-75.2"))
    assert answer(db, 4)[1]["aov"] == 200
    assert answer(db, 6)[1]["contribution_per_order"] == pytest.approx(
        (-62.2 - 40.2 + 25.8 - 4600) / 3
    )
    result = answer(db, 12)[0]
    assert (result["control_users"], result["treatment_users"]) == (2, 1)
    assert (result["control_mean"], result["treatment_mean"], result["lift_pct"]) == (0.5, 2, 300)


def test_no_negative_and_indivisible_shares(build, rows):
    rows.append(dict(rows[2], order_id="7", gmv="1000"))
    db = calculate(build(rows), fixed="1")
    assert answer(db, 7)[0]["finding"].startswith("No city")
    assert db.sql("select sum(allocated_fixed) from order_economics").fetchone() == (1,)


def test_empty_night_is_still_expensed(build, rows):
    db = calculate(build([rows[3]]))
    assert answer(db, 6)[1] == dict(
        band="Night", orders=0, contribution=-4600, contribution_per_order=None
    )
    assert answer(db, 7)[0]["finding"] == "No night orders"
    for number, field in [(4, "aov"), (5, "on_time_pct"), (8, "repeat_pct"), (9, "refund_pct")]:
        assert answer(db, number)[-1][field] is None
