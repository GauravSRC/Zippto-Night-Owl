from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from zippto_night_owl.review import read_json
from zippto_night_owl.robustness import OUTCOMES, analyze, baseline


def test_centered_effect_on_randomized_population():
    rng = np.random.default_rng(916)
    n = 600
    active = rng.integers(0, 8, size=n)
    city = rng.choice(["A", "B", "C", "D"], size=n)
    t = rng.permutation(np.arange(n) % 2)
    effect = 5 + 0.5 * active - 2 * (city == "D")
    df = pd.DataFrame(
        dict(
            customer_id=np.arange(n),
            pre_orders=active,
            city=city,
            experiment_group=np.where(t, "free_delivery", "control"),
            orders=10,
            night_orders=rng.poisson(1.2, size=n),
            night_variable_contribution=rng.normal(size=n),
            total_variable_contribution=20 * active
            + 4 * (city == "A")
            + t * effect
            + rng.normal(scale=0.1, size=n),
        )
    )
    x = baseline(df)
    changed = df.assign(
        orders=0, night_orders=0, total_variable_contribution=-1, experiment_group="control"
    )
    pd.testing.assert_frame_equal(baseline(changed), x)
    np.testing.assert_allclose(x.mean(), 0, atol=1e-10)
    result, segments = analyze(df)
    adj = result["adjustments"][0]["adjusted"]
    assert adj["difference"] == pytest.approx(effect.mean(), abs=0.03)
    # Independent HC3 sandwich for the centered contrast.
    design = np.column_stack((np.ones(n), t, x, x.to_numpy() * t[:, None]))
    inv = np.linalg.inv(design.T @ design)
    coef = inv @ design.T @ df.total_variable_contribution.to_numpy()
    leverage = ((design @ inv) * design).sum(axis=1)
    residuals = (df.total_variable_contribution.to_numpy() - design @ coef) / (1 - leverage)
    assert adj["se"] == pytest.approx(np.linalg.norm((design @ inv[:, 1]) * residuals))
    assert segments.small_arm.all()
    with pytest.raises(ValueError):
        analyze(pd.concat([df, df.iloc[:1]]))


def test_segment_totals_match_assignment():
    root = Path("reports/generated")
    df = pd.read_csv(root / "segments.csv")
    result = read_json(root / "robustness.json")
    assert result["assigned"] == 42000 and len(df) == 14 and len(result["interactions"]) == 4
    assert set(df.metric) == set(OUTCOMES)
    assert set(df[df.partition == "pre_orders"].segment) == {"0", "1–3", "4+"}
    assert all(i["holm_p"] >= i["p"] for i in result["interactions"])
    for (_, metric), g in df.groupby(["partition", "metric"]):
        assert g.free_delivery_n.sum() + g.control_n.sum() == 42000
        assert g.free_delivery_nonbuyers.sum() + g.control_nonbuyers.sum() == result["nonbuyers"]
        if metric == "night_orders":
            assert g.free_delivery_no_night.sum() + g.control_no_night.sum() > result["nonbuyers"]
    for adj in result["adjustments"]:
        effect = next(
            r
            for file in ("effects", "spillover")
            for r in read_json(root / f"{file}.json")
            if r["metric"] == adj["metric"]
        )
        assert adj["raw"]["difference"] == pytest.approx(effect["difference"])
