import json

import pytest

from evaluation.oracle import check, same
from evaluation.score import summary
from evaluation.trials import DATA, assistant, cases, routing, trial
from zippto_night_owl.language import RoutingError, normalize
from zippto_night_owl.smoke import evaluate


def test_partition_and_mocked_development():
    dev, hold = cases("development"), cases("evaluation")
    assert len(dev) == len(hold) == 30
    assert len({x["id"] for x in dev + hold}) == 60
    assert {x["group"] for x in dev}.isdisjoint({x["group"] for x in hold})
    for c in dev:
        row = trial(c, routing, "mock", "gemini-test")
        if c["id"] == "R30":
            assert row["behavior"] == "clarify"
        else:
            assert row["behavior"] == c["expected"]
            if c["allowed"]:
                assert normalize(row["request"]) in list(map(normalize, c["allowed"]))


def test_direct_labeled_routes_independent_of_generation():
    for split in ("development", "evaluation"):
        for c in cases(split):
            for r in c["allowed"]:
                result = assistant.dispatch(DATA, r)
                assert all(check(result, r).values()), c["id"]
    assert same(1.0, "1.00000001") and not same(10, 11)


def test_ranking_direction_dates_and_smoke_aliases():
    r = routing.validate(dict(intent="ranking", metric="orders"), "Worst 2 cities for orders")
    assert r["direction"] == "asc" and r["k"] == 2
    answer = assistant.dispatch(DATA, r)
    assert len(answer.rows) == 2 and answer.rows[0]["orders"] <= answer.rows[1]["orders"]
    with pytest.raises(RoutingError):
        routing.validate(dict(r, k=True))
    item = {}
    evaluate(item, dict(intent="forecast", city="All cities"), dict(intent="forecast"))
    assert item["matched"]
    for period in ("last summer", "today", "early October", "31 Feb", "2026-10-32"):
        with pytest.raises(RoutingError):
            routing.validate(dict(intent="overview", metric="orders"), f"Orders {period}")


def test_timeout_and_malformed_are_not_appropriate_refusals(monkeypatch):
    case = cases("development")[7]

    def timeout(*args):
        raise TimeoutError("private payload")

    monkeypatch.setattr(routing, "generate", timeout)
    row = trial(case, routing, "mock", "gemini-test", live=True)
    assert row["error"] == "timeout" and row["behavior"] == "provider_error"
    assert "private" not in json.dumps(row)
    row.update(supported=False, success=False)
    assert summary([row])["availability"] == [0, 1]
    assert summary([row])["handling"] == [0, 1]
    assert (
        trial(dict(case, mock={"sql": "drop table examples"}), routing, "mock", "gemini-test")[
            "error"
        ]
        == "malformed"
    )


def test_since_launch_retest():
    row = trial(
        next(c for c in cases("evaluation") if c["id"] == "R41"), routing, "dummy", "gemini-test"
    )
    assert normalize(row["request"]) == normalize(dict(intent="overview", metric="orders"))


def test_scores_reconcile_without_calling_gemini():
    from pathlib import Path

    from evaluation.trials import DIGEST
    from zippto_night_owl.review import read_json

    root = Path("evaluation/results")
    scores = read_json(Path("reports/generated/assistant_evaluation.json"))
    refs = read_json(root / "references.json")
    assert scores["analytical"] == [sum(x["numeric"] and x["evidence"] for x in refs), len(refs)]
    for name in ("development_mock", "evaluation_mock", "evaluation_live"):
        study = read_json(root / f"{name}.json")
        assert study["meta"]["fixture"] == DIGEST and study["scores"] == scores[name]
        for version, rows in study["rows"].items():
            assert len(rows) == len({r["id"] for r in rows}) == 30
            assert summary(rows) == {
                k: v for k, v in scores[name][version].items() if k != "paired_success"
            }
            assert all(not r["cached"] for r in rows)
