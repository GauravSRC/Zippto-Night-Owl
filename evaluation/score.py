"""Score preserved trials offline. No key or network needed."""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from zippto_night_owl.language import normalize
from zippto_night_owl.storage import dump

from .oracle import check, expected
from .trials import CACHE, DATA, cases, metadata, versions

OUTPUT = Path("evaluation/results")
OP = {"intent", "metric", "question"}


def parts(req, operation):
    return {k: v for k, v in normalize(req).items() if (k in OP) == operation}


def score(c, row, engine):
    item = dict(row, supported=c["expected"] == "answer")
    behavior = row["behavior"]
    item["success"] = behavior == c["expected"]
    if behavior != "answer":
        return item
    r = row["request"]
    allowed = c["allowed"]
    item.update(
        operation=any(parts(x, True) == parts(r, True) for x in allowed),
        scope=any(parts(x, False) == parts(r, False) for x in allowed),
    )
    match = any(normalize(x) == normalize(r) for x in allowed)
    result = engine.dispatch(DATA, r)
    item["evidence"] = all(
        getattr(result, k).strip() for k in "scope definition evidence source snapshot kind".split()
    )
    if match:
        item.update(check(result, r))
    item["success"] = match and item["numeric"] and item["evidence"]
    return item


def summary(rows):
    valid = [r for r in rows if r["supported"]]
    other = [r for r in rows if not r["supported"]]
    answered = [r for r in rows if r["behavior"] == "answer"]
    timed = [r for r in rows if r["attempts"] and not r["cached"]]
    lat = [r["latency_ms"] for r in timed if r["latency_ms"] is not None]
    errors = Counter(r["error"] for r in timed if r.get("error"))

    def ratio(group, key):
        return [sum(bool(r.get(key)) for r in group), len(group)]

    return dict(
        success=ratio(rows, "success"),
        coverage=[sum(r["behavior"] == "answer" for r in valid), len(valid)],
        operation=ratio(valid, "operation"),
        scope=ratio(valid, "scope"),
        numeric=ratio([r for r in valid if "numeric" in r], "numeric"),
        false_refusal=[sum(r["behavior"] in ("unsupported", "clarify") for r in valid), len(valid)],
        handling=ratio(other, "success"),
        evidence=ratio(answered, "evidence"),
        unrun=[r["id"] for r in rows if r["behavior"] == "unrun"],
        failures=[r["id"] for r in rows if not r["success"] and r["behavior"] != "unrun"],
        cached=sum(r["cached"] for r in rows),
        attempts=len(timed),
        latency_n=len(lat),
        errors=dict(errors),
        availability=[len(timed) - sum(errors.values()), len(timed) - errors["lost_write"]],
        latency_ms=[round(float(np.percentile(lat, p)), 1) for p in (50, 95)] if lat else None,
    )


def publish(split, mode, systems):
    file = f"{split}_{mode}.json"
    run = json.loads((CACHE / file).read_text())
    if run["meta"] != metadata(systems, run["meta"]["model"]):
        raise ValueError("Changed source or snapshot. Preserve first scores.")
    by_id = {(r["version"], r["id"]): r for r in run["rows"]}
    rows = {}
    for v, (_, engine) in systems.items():
        rows[v] = [
            score(
                c,
                by_id.get(
                    (v, c["id"]),
                    dict(version=v, id=c["id"], attempts=0, cached=False, behavior="unrun"),
                ),
                engine,
            )
            for c in cases(split)
        ]
    paired = set.intersection(
        *[{r["id"] for r in group if r["behavior"] != "unrun"} for group in rows.values()]
    )
    scores = {v: summary(group) for v, group in rows.items()}
    for v, group in rows.items():
        scores[v]["paired_success"] = summary([r for r in group if r["id"] in paired])["success"]
    dump(OUTPUT / file, dict(meta=run["meta"], scores=scores, rows=rows))
    return scores


def main():
    systems = versions()
    OUTPUT.mkdir(exist_ok=True)
    reference = []
    for split in ("development", "evaluation"):
        for c in cases(split):
            for r in c["allowed"]:
                result = systems["candidate"][1].dispatch(DATA, r)
                reference.append(
                    dict(
                        id=c["id"],
                        request=normalize(r),
                        expected=expected(**normalize(r)),
                        **check(result, r),
                    )
                )
    dump(OUTPUT / "references.json", reference)
    info = dict(analytical=[sum(t["numeric"] and t["evidence"] for t in reference), len(reference)])
    for split, mode in (("development", "mock"), ("evaluation", "mock"), ("evaluation", "live")):
        if (CACHE / f"{split}_{mode}.json").is_file():
            info[split + "_" + mode] = publish(split, mode, systems)
    dump(Path("reports/generated/assistant_evaluation.json"), info)
    print(info["analytical"])
    for group, d in list(info.items())[1:]:
        print(group, [(k, r["success"], r["failures"], r["errors"]) for k, r in d.items()])


if __name__ == "__main__":
    main()
