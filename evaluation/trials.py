"""Run fixed public inputs only. Never serialize the provider response or credentials."""

import argparse
import importlib.util
import json
import subprocess
import sys
import time
import tomllib
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

from zippto_night_owl import assistant, language, routing
from zippto_night_owl.storage import checksum, dump

FIXTURE = Path("evaluation/cases.v1.jsonl")
DIGEST = "a04abfa8f9084811230ebf4efc761489b76483e733df3e76dca3322c43682ce8"
BASE = "12eb24cec995ae72b8268e808ad8486ff43a3781"
SOURCE = Path("src/zippto_night_owl")
DATA = Path("app_data")
CACHE = Path("artifacts/router-v1")
PAUSE = 12.5


def cases(split):
    if checksum(FIXTURE) != DIGEST:
        raise ValueError("Fixture changed. Create a new study.")
    return [
        c
        for c in map(json.loads, FIXTURE.read_text(encoding="utf8").splitlines())
        if c["split"] == split
    ]


def reference(name):
    # Trusted historical source only. The revision and two filenames are constants.
    if name not in {"routing", "assistant"}:
        raise ValueError("Unknown baseline")
    file = CACHE / "original" / (name + ".py")
    file.parent.mkdir(exist_ok=True, parents=True)
    file.write_bytes(
        subprocess.check_output(["git", "show", f"{BASE}:{SOURCE.as_posix()}/{name}.py"])
    )
    spec = importlib.util.spec_from_file_location("zippto_night_owl._original_" + name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def versions():
    old = reference("routing")
    dispatch = reference("assistant")
    dispatch.validate = old.validate
    return {"original": (old, dispatch), "candidate": (routing, assistant)}


def metadata(systems, model):
    def digest(data):
        return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    return dict(
        fixture=DIGEST,
        baseline=BASE,
        model=model,
        snapshot=checksum(DATA / "bundle.json"),
        versions={
            v: dict(
                code=digest(
                    [
                        checksum(Path(m.__file__))
                        for m in ((r, a, language) if v == "candidate" else (r, a))
                    ]
                ),
                prompt=digest(r.INSTRUCTIONS),
                schema=digest(r.SCHEMA),
            )
            for v, (r, a) in systems.items()
        },
    )


def trial(case, router, key, model, live=False):
    row = dict(id=case["id"], utc=datetime.now(timezone.utc).isoformat(), attempts=0, cached=False)

    def provider(key, model, text):
        if not live:
            return json.dumps(case["mock"])
        start = time.monotonic()
        row["attempts"] = 1
        try:
            return router.generate(key, model, text)
        except Exception as e:
            code = getattr(e, "code", None) or getattr(e, "status_code", None)
            row["error"] = (
                "quota"
                if code == 429
                else "access"
                if code in (400, 401, 403, 404)
                else "timeout"
                if "timeout" in type(e).__name__.lower()
                else "provider"
            )
            raise
        finally:
            row["latency_ms"] = round(1000 * (time.monotonic() - start), 1)

    try:
        req = router.route(case["text"], key, model, provider)
        row.update(behavior="answer", request=req)
    except router.RoutingError as e:
        if "error" in row:
            row["behavior"] = "provider_error"
        elif any(s in str(e) for s in ("usable request", "unknown fields", "Unknown operation")):
            row.update(behavior="invalid", error="malformed")
        elif hasattr(e, "behavior"):
            row["behavior"] = e.behavior
        else:
            row["behavior"] = "unsupported" if "short aggregate" in str(e) else "clarify"
    return row


def study(split, live=False, budget=0):
    systems = versions()
    key, model = "offline", routing.DEFAULT_MODEL
    if live:
        if not 1 <= budget <= 60:
            raise ValueError("Specify a live request budget from 1 to 60")
        path = Path(".streamlit/secrets.toml")
        try:
            config = tomllib.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
        except (ValueError, OSError):
            raise SystemExit("Check private TOML configuration") from None
        key, model = (
            config.get("GEMINI_API_KEY"),
            config.get("GEMINI_MODEL") or routing.DEFAULT_MODEL,
        )
        if not key or model != routing.DEFAULT_MODEL:
            raise SystemExit("Need the authorized free-tier model and a private replacement key")
    mode = "live" if live else "mock"
    path = CACHE / f"{split}_{mode}.json"
    meta = metadata(systems, model if live else "mock")
    run = {"meta": meta, "rows": []}
    pending = CACHE / (path.stem + ".pending")
    if pending.exists():
        pending.replace(path)
    if path.exists():
        run = json.loads(path.read_text())
        if run["meta"] != meta:
            if split == "evaluation" or live:
                raise ValueError("Study inputs changed. Keep the original results.")
            run = {"meta": meta, "rows": []}
    done = {(r["id"], r["version"]) for r in run["rows"]}
    attempts = 0
    for n, c in enumerate(cases(split)):
        for version in list(systems)[:: 1 if n % 2 == 0 else -1]:
            if (c["id"], version) in done:
                continue
            if live and attempts >= budget:
                return
            if live and (attempts or done):
                time.sleep(PAUSE)
            row = trial(c, systems[version][0], key, model, live)
            attempts += row["attempts"]
            run["rows"].append(dict(row, version=version))
            # Journal a new result before replacing the index. On Windows a
            # simultaneous reader can briefly block replacement.
            journal = CACHE / (path.stem + ".pending")
            dump(journal, run)
            for retry in range(10):
                try:
                    journal.replace(path)
                    break
                except PermissionError:
                    if retry == 9:
                        raise
                    time.sleep(0.2)
            if live:
                print(c["id"], version, attempts, row.get("error", "recorded"), flush=True)
                if row.get("error") in {"quota", "access"}:
                    return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["development", "evaluation"])
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--budget", type=int, default=0)
    opts = parser.parse_args()
    study(opts.split, opts.live, opts.budget)
