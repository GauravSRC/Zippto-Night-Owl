import pandas as pd
import pytest

from zippto_night_owl.inference import compare, split
from zippto_night_owl.longitudinal import paired


def test_novelty_pairs_both_periods_per_person():
    rows = []
    # A has constant weekly demand. B increases by two, control never buys.
    for i, name in enumerate("ABCD"):
        for week in range(1, 9):
            orders = 1 if i == 0 else 2 if i == 1 and week > 2 else 0
            rows.append(
                dict(
                    customer_id=name,
                    week=week,
                    night_orders=orders,
                    experiment_group="control" if i >= 2 else "free_delivery",
                    night_variable_contribution=orders * 5,
                    night_sensitivity_variable=-orders * 2,
                )
            )
    panel = pd.DataFrame(rows)
    change = paired(panel)
    assert list(change.night_orders) == [0, 2, 0, 0]
    result = compare(split(change), "night_variable_contribution")
    assert result["difference"] == 5
    assert result["free_delivery_n"] == 2 and result["low"] < 0 < result["high"]
    assert compare(split(change), "night_sensitivity_variable")["difference"] == -2
    with pytest.raises(ValueError):
        paired(panel.iloc[1:])
    with pytest.raises(ValueError):
        paired(pd.concat([panel, panel.iloc[:1]]))
