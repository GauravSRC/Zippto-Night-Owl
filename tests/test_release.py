"""Public evidence is independently verifiable without original event files."""

from decimal import Decimal
from pathlib import Path

import pandas as pd

from zippto_night_owl.assistant import dispatch
from zippto_night_owl.bundle import validate
from zippto_night_owl.documents import documents
from zippto_night_owl.metrics import overview
from zippto_night_owl.review import read_json
from zippto_night_owl.scenarios import compare, inputs
from zippto_night_owl.storage import checksum, manifest

ROOT = Path(__file__).parents[1]
PUBLIC = ROOT / "app_data"


def test_snapshot_and_publication_sources():
    index = validate(PUBLIC)
    pdf = documents(ROOT)
    assert index["source_digest"] == manifest({})["code_sha256"] == pdf["analysis"]
    for name, expected in pdf["generator"].items():
        assert checksum(ROOT / "publication" / name) == expected
    for report in (PUBLIC / "reports").glob("*"):
        assert report.read_bytes() == (ROOT / "reports/generated" / report.name).read_bytes()
    assert (PUBLIC / "reports/spillover.csv").stat().st_size > 100


def test_cross_view_reconciliation():
    data = inputs(PUBLIC)
    t = overview(PUBLIC, band="Night")[0]
    bridge = next(r for r in read_json(PUBLIC / "reports/bridge.json") if r["band"] == "Night")
    for name in (
        "orders",
        "fixed_cost",
        "fees",
        "gross_gmv",
        "net_revenue",
        "packaging_cost",
        "rider_cost",
        "contribution",
        "sensitivity_contribution",
    ):
        assert Decimal(bridge[name]) == t[name]
    assert (
        t["net_revenue"] - t["rider_cost"] - t["packaging_cost"] - t["fixed_cost"]
        == t["contribution"]
    )
    assert t["contribution"] == compare(data)[0]["contribution"]
    assert t["sensitivity_contribution"] == compare(data, cash=True)[0]["contribution"]
    assert (
        t["orders"]
        == dispatch(PUBLIC, dict(intent="overview", metric="orders", band="Night")).rows[0][
            "orders"
        ]
    )
    forecast = dispatch(PUBLIC, dict(intent="forecast")).rows[0]
    observed = pd.read_csv(PUBLIC / "reports/daily_demand.csv")
    assert sum(observed.orders) == t["orders"]
    assert (forecast["start"], forecast["end"]) == ("2026-11-23", "2026-12-20")
    night = next(
        r
        for r in dispatch(PUBLIC, dict(intent="official", question=6)).rows
        if r["band"] == "Night"
    )
    assert night["contribution_per_order"] == t["contribution_per_order"]


def test_entrypoint_refresh_without_new_module_attribute(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from zippto_night_owl import delivery

    # Simulate an earlier import still in sys.modules when the entrypoint is refreshed.
    monkeypatch.delattr(delivery, "RELEASE", raising=False)
    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(PUBLIC))
    page = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    assert not page.exception and not page.error
    release = read_json(ROOT / "src/zippto_night_owl/release.json")
    assert f"Release {release['release']}" in page.caption[0].value
    assert release["snapshot"][:12] in page.caption[0].value
    page.button_group(key="section").set_value("Forecast").run()
    assert not page.exception and page.metric[0].value == "14,322.7"
