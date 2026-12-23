import numpy as np
import pandas as pd
import pytest

from zippto_night_owl.inference import compare, effects, holm, resample, split


def sample():
    return pd.DataFrame(
        dict(
            customer_id=list("abcdef"),
            experiment_group=["free_delivery"] * 3 + ["control"] * 3,
            night_orders=[1, 3, 0, 0, 1, 0],
            converted=[1, 1, 0, 0, 1, 0],
            night_gross_gmv=[100, 600, 0, 0, 100, 0],
            night_variable_contribution=[-10, 4, 0, 0, 3, 0],
        )
    )


def test_paired_user_effects():
    frame = sample()
    result = effects(frame, draws=200, seed=7)
    assert result == effects(frame.iloc[::-1], draws=200, seed=7)
    count, money, conversion, aov = result
    assert count["control_n"] == 3 and count["control_estimate"] == 1 / 3
    assert conversion["difference"] == pytest.approx(100 / 3)
    assert aov["free_delivery_estimate"] == 175 and aov["difference"] == 75
    assert money["difference"] == -3 and "lift_pct" not in money
    assert 0 < count["valid_draws"] < 200
    assert holm([0.04, 0.01, 0.03, 0.25]) == pytest.approx([0.09, 0.04, 0.09, 0.25])
    assert all(r["holm_p"] >= r["p"] for r in result)


def test_resampling_and_invalid_units():
    frame = sample()
    frame["night_gross_gmv"] = 10 * frame.night_orders
    vals = resample(frame, 120, np.random.default_rng(17))["night_aov"]
    assert np.nanmin(vals) == np.nanmax(vals) == 10
    with pytest.raises(ValueError, match="one row"):
        split(pd.concat([frame, frame]))
    frame["night_orders"] = 0
    with pytest.raises(ValueError, match="denominator"):
        compare(split(frame), "night_aov")
