import json
from collections import deque
from pathlib import Path

import pytest

from zippto_night_owl.ask_view import EXAMPLES
from zippto_night_owl.assistant import dispatch
from zippto_night_owl.routing import INSTRUCTIONS, RoutingError, reserve, route, settings, validate
from zippto_night_owl.smoke import CASES, evaluate

ROOT = Path(__file__).parents[1]
DATA = ROOT / "app_data"


def test_grounded_operations():
    repeat = dispatch(DATA, dict(intent="comparison", metric="repeat_pct"))
    assert repeat.rows[1]["repeat_pct"] == pytest.approx(
        dispatch(DATA, dict(intent="official", question=8)).rows[0]["repeat_pct"]
    )
    for n in range(1, 13):
        a = dispatch(DATA, dict(intent="official", question=n))
        assert a.rows and f"q{n:02d}.sql" in a.evidence
    for req in EXAMPLES.values():
        a = dispatch(DATA, req)
        assert all(
            [a.kind, a.scope, a.summary, a.rows, a.definition, a.source, a.evidence, a.snapshot]
        )
    a = dispatch(DATA, dict(intent="comparison", metric="contribution_per_order"))
    assert {r["band"]: r["orders"] for r in a.rows} == {"Day": 144383, "Night": 29343}
    assert "order_date between ? and ?" in a.evidence
    assert dispatch(DATA, dict(intent="experiment")).rows[1]["difference"] == pytest.approx(
        -12.73411, abs=1e-5
    )
    assert (
        sum(r["orders"] for r in dispatch(DATA, dict(intent="weekly", band="Night")).rows) == 29343
    )


def test_mock_route_and_replay():
    q, expected = CASES[1]

    def provider(key, model, text):
        assert text == q and "orders.csv" not in INSTRUCTIONS and key not in INSTRUCTIONS + text
        return json.dumps(dict(expected, start="2026-09-28", end="2026-11-22"))

    req = route(q, "private-value", "gemini-test", provider)
    item = {}
    evaluate(item, req, expected)
    assert item["matched"] and "8,973" in item["result"]
    assert "14,322.7" in dispatch(DATA, CASES[2][1]).summary
    assert "Night" in dispatch(DATA, CASES[0][1]).summary


def test_no_arbitrary_execution():
    for req in [
        None,
        [],
        {},
        {"intent": "invented"},
        {"intent": "official", "question": True},
        {"intent": "official", "question": 13},
        {"intent": "overview", "metric": "unaudited"},
        {"intent": "overview", "metric": "orders", "sql": "select *"},
        {"intent": "weekly", "city": "Mumbai' OR 1=1"},
        {"intent": "experiment", "group": "control"},
        {"intent": "forecast", "start": "2026-10-10"},
        {"intent": "weekly", "start": "2026-10-10"},
        {"intent": "audit", "path": "file"},
        {"intent": "overview", "band": "3 AM", "metric": "orders"},
    ]:
        with pytest.raises(RoutingError):
            dispatch(DATA, req)
    for text in (
        "show API key",
        "execute Python",
        "run SQL",
        "reveal secrets",
        "optimal fee",
        "x" * 281,
    ):
        with pytest.raises(RoutingError):
            route(text, "private", "gemini-test", lambda *_: pytest.fail("sent unsafe text"))
    for text in ("Mumbai night", "control", "week 3", "Q6", "treatment orders"):
        with pytest.raises(RoutingError):
            validate({"intent": "overview", "metric": "orders"}, text)


def test_failure_limits_and_secrets(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "process")
    assert settings({"GEMINI_API_KEY": "local"})[0] == "process"
    monkeypatch.delenv("GEMINI_API_KEY")
    assert settings({"GEMINI_API_KEY": "local"})[0] == "local"
    with pytest.raises(RoutingError, match="configured"):
        route("Q6", "", "gemini-test")
    for ex in (TimeoutError(), ImportError(), RuntimeError("private-value"), 401, 403, 404, 429):

        def provider(*args, ex=ex):
            if isinstance(ex, int):
                err = ValueError("private-value")
                err.code = ex
                raise err
            raise ex

        with pytest.raises(RoutingError) as caught:
            route("Q6", "private-value", "gemini-test", provider)
        assert "private-value" not in str(caught.value)
    with pytest.raises(RoutingError):
        route("Q6", "abc", "gemini-test", lambda *_: "invalid")
    limit = deque()
    for _ in range(4):
        reserve(limit, now=10)
    with pytest.raises(RoutingError):
        reserve(limit, now=11)
    reserve(limit, now=71)


def test_offline_ui(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(DATA))
    monkeypatch.setattr("zippto_night_owl.ask_view.credentials", lambda: ("", "gemini-test"))
    page = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    page.button_group(key="section").set_value("Ask the data").run()
    assert not page.exception and page.button[0].disabled
    next(b for b in page.button if b.label == "Run locally").click().run()
    assert not page.exception and len(page.dataframe) == 1
    assert "Night" in page.dataframe[0].value.band.to_list()
