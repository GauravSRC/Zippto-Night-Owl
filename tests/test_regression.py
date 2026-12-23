"""Version-specific diagnostics only. Never feed these observations into calculations."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from zippto_night_owl.review import verify_answers

ROOT = Path(__file__).parents[1]
OUT = ROOT / "artifacts"


@pytest.mark.skipif(not (OUT / "reports/manifest.json").exists(), reason="Needs local v1.1 run")
def test_supplied_v11_regressions():
    def report(name):
        return json.loads((OUT / "reports" / name).read_text(encoding="utf-8"))

    assert verify_answers(OUT) == 12
    assert report("answers.json") == json.loads(
        (ROOT / "reports/generated/answers.json").read_text(encoding="utf-8")
    )
    audit = report("audit.json")
    assert audit["city_corrections"] == 102359
    assert [audit["issues"][k] for k in ("raw_rows", "order_id_extras", "utc_stamped")] == [
        340249,
        3702,
        102224,
    ]
    clean = report("cleaning.json")
    assert (clean["delivered"], clean["refunds"], clean["store_nights"]) == (316981, 10005, 896)
    assert sum(clean["delivered_by_city"].values()) == clean["delivered"]
    day, night = report("bridge.json")
    assert (day["orders"], night["orders"]) == (144383, 29343)
    assert Decimal(night["fixed_cost"]) == 2060800
    assert Decimal(night["contribution"]) == Decimal("-714893.0512")
    assert Decimal(night["sensitivity_contribution"]) == Decimal("-1010511.7096")
    assert float(day["contribution"]) / day["orders"] == pytest.approx(94.882926)
    q = report("answers.json")[-1]["results"][0]
    assert (
        q["treatment_orders"],
        q["treatment_users"],
        q["control_orders"],
        q["control_users"],
    ) == (15754, 21098, 13589, 20902)
    if report("manifest.json")["analysis"] == "phase2":
        effect = report("effects.json")[0]
        assert effect["lift_pct"] == pytest.approx(q["lift_pct"])
        assert effect["free_delivery_n"] + effect["control_n"] == 42000
