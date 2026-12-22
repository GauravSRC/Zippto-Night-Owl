import pytest


def test_boundaries_survivors_and_attribution(build, rows):
    db = build(rows)
    assert db.sql(
        "select order_id,band,local_hour,post_launch,week_label from delivered order by 1"
    ).fetchall() == [
        ("1", "Night", 0, True, "Post-launch 1"),
        ("2", "Night", 3, True, "Post-launch 1"),
        ("3", "Day", 4, True, "Post-launch 1"),
        ("6", "Day", 23, False, "Pre-launch 1"),
    ]
    assert db.sql("select source_row,kept_row,city from duplicates").fetchone() == (
        2,
        1,
        "Bengaluru",
    )
    assert db.sql(
        "select refund_id,parent_id,day(refund_ist),day(order_date),band,experiment_group from refunds"
    ).fetchall() == [("1-R", "1", 29, 28, "Night", "free_delivery")]
    assert db.sql(
        "select count(*),sum(refund_count),sum(refunded_gmv) from delivered"
    ).fetchone() == (4, 1, 40)
    assert db.sql("select count(*) from store_calendar").fetchone() == (2,)
    assert db.sql(
        "select orders,night_orders from user_outcomes where customer_id='C'"
    ).fetchone() == (0, 0)
    assert db.sql("select count(*) from user_weeks").fetchone() == (3,)


def test_duplicate_dimension_fails(build, rows):
    with pytest.raises(ValueError, match="duplicate stores"):
        build(rows, duplicate=True)


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"gmv": "101"}, "Conflicting duplicate"),
        ({"city": "Atlantis", "order_id": "7"}, "Unexpected city"),
        ({"source_system": "legacy_pos"}, "source_time_mismatch"),
    ],
)
def test_critical_issues(build, rows, change, reason, tmp_path):
    rows[1].update(change)
    with pytest.raises(ValueError, match=reason):
        build(rows)
    if "source_system" not in change:
        assert (tmp_path / "quarantine.parquet").exists()
