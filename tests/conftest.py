"""Tiny hand-calculable source strings for cleaning and accounting tests."""

from datetime import date

import pandas as pd
import pytest

from zippto_night_owl.audit import inspect_orders
from zippto_night_owl.clean import clean
from zippto_night_owl.storage import connect


def event(key, timestamp, **changes):
    row = dict(
        order_id=key,
        customer_id="A",
        store_id="S",
        rider_id="R",
        city="BLR",
        created_at=timestamp,
        source_system="legacy_pos" if timestamp.endswith("Z") else "app",
        status="DELIVERED",
        gmv="100",
        discount="10",
        delivery_fee="5",
        promo_code="",
        promised_minutes="15",
        delivered_minutes="15",
        is_test="False",
        source_file="orders.csv",
    )
    row.update(changes)
    return row


@pytest.fixture
def rows():
    return [
        event("1", "2026-09-27T18:30:00Z"),
        event("1", "2026-09-28 00:00:00", city=" bengaluru "),
        event("2", "2026-09-28 03:59:59", delivered_minutes="16"),
        event("3", "2026-09-28 04:00:00", customer_id="B"),
        event(
            "1-R",
            "2026-09-29 09:00:00",
            status="REFUNDED",
            gmv="-40",
            discount="0",
            delivery_fee="0",
            delivered_minutes="",
        ),
        event("4", "2026-09-28 12:00:00", is_test="True", customer_id="QA"),
        event("5", "2026-09-28 12:00:00", status="CANCELLED", delivered_minutes=""),
        event("6", "2026-09-27T18:29:59Z"),
    ]


@pytest.fixture
def build(tmp_path):
    with connect() as db:

        def load(rows, duplicate=False):
            orders = pd.DataFrame(rows)
            orders["source_row"] = orders.index + 1
            db.register("raw_orders", orders)
            db.register(
                "raw_customers",
                pd.DataFrame(
                    dict(customer_id=list("ABC"), city="Bengaluru", signup_date="2026-09-01")
                ),
            )
            db.register("raw_riders", pd.DataFrame(dict(rider_id=["R"], city="Bengaluru")))
            db.register(
                "raw_stores",
                pd.DataFrame(
                    dict(
                        store_id=["S", "S" if duplicate else "T", "U"],
                        city="Bengaluru",
                        night_enabled=["True", "True", "False"],
                    )
                ),
            )
            db.register(
                "raw_experiment_assignment",
                pd.DataFrame(
                    dict(
                        customer_id=list("ABC"),
                        experiment_group=["free_delivery", "control", "control"],
                        assigned_at="2026-09-28",
                    )
                ),
            )
            clean(
                db,
                tmp_path,
                tmp_path,
                inspect_orders(db),
                date(2026, 9, 21),
                date(2026, 9, 28),
                date(2026, 9, 28),
            )
            return db

        yield load
