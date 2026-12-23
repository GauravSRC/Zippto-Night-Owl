from pathlib import Path

import pandas as pd
import pytest

from zippto_night_owl.benchmarks import joint
from zippto_night_owl.review import read_json
from zippto_night_owl.storage import checksum

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "app_data/reports"


def test_evaluation_inventory_and_reconciliation():
    assert checksum(REPORTS / "assistant_evaluation.json") == checksum(
        ROOT / "src/zippto_night_owl/assistant_evaluation.json"
    )
    meta, point, _ = joint(REPORTS)
    out = read_json(REPORTS / "outlook.json")
    assert out["path_sha256"] == meta["int32_le_sha256"]
    assert out["draws"] == meta["draws"]
    calendar = pd.read_csv(REPORTS / "future_calendar.csv")
    assert calendar.groupby("night").store_id.nunique().eq(16).all() and len(calendar) == 448
    assert set(calendar.night) == set(meta["dates"])
    for name in ("primary", "cash"):
        result = out[name]
        assert result["orders"] == pytest.approx(point.sum())
        assert result["fixed"] == calendar.fixed_cost.sum()
        assert result["contribution"] == pytest.approx(
            sum(x["contribution"] for x in result["cities"])
        )
        assert result["low95"] < result["high95"]
        assert len(result["grid"]) == 16
    assert len(pd.read_csv(REPORTS / "forecast_comparison.csv")) == 90
    assert len(pd.read_csv(REPORTS / "interval_quality.csv")) == 12
    assert "customer_id" not in (REPORTS / "segments.csv").read_text(encoding="utf8")


def test_no_serving_dependency_on_old_builder_schema(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from zippto_night_owl import bundle

    # Earlier imported builder modules can outlive a Streamlit entrypoint refresh.
    monkeypatch.setattr(bundle, "validate", lambda root: pytest.fail("Stale builder"))
    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(ROOT / "app_data"))
    page = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    assert not page.exception and not page.error
    assert "Dashboard schema 3" in page.caption[0].value
    for section, buttons in (
        ("Ask the data", {"Download routing scores"}),
        (
            "Scenarios",
            {"Download outlook.json", "Download future_calendar.csv", "Download joint_paths.json"},
        ),
    ):
        page.button_group(key="section").set_value(section).run()
        assert not page.exception and not page.error
        assert buttons <= {b.proto.label for b in page.get("download_button")}
