"""Opt in with python -m zippto_night_owl.smoke --live."""

import argparse
import json
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from .assistant import dispatch
from .config import END, LAUNCH
from .routing import RoutingError, route, settings

CASES = (
    ("Show official Q6", {"intent": "official", "question": 6}),
    (
        "How many night orders were delivered in Mumbai since launch?",
        {"intent": "overview", "metric": "orders", "band": "Night", "city": "Mumbai"},
    ),
    ("Show the published four-week night order forecast", {"intent": "forecast"}),
)


def evaluate(item, request, expected):
    def normalized(req):
        if req["intent"] == "overview":
            return dict(
                {
                    "start": str(LAUNCH),
                    "end": str(END),
                    "group": "All",
                    "city": "All cities",
                    "band": "All",
                },
                **req,
            )
        return req

    answer = dispatch(Path("app_data"), request)
    item.update(
        request=request, matched=normalized(request) == normalized(expected), result=answer.summary
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.parse_args()
    path = Path(".streamlit/secrets.toml")
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    except (ValueError, OSError):
        parser.error("Check the local TOML file without sharing its contents")
    key, model = settings(config)
    outcomes = []
    for question, expected in CASES:
        item = {"question": question, "utc": datetime.now(timezone.utc).isoformat()}
        try:
            request = route(question, key, model)
            item["model"] = model
            evaluate(item, request, expected)
        except RoutingError as exc:
            item.update(error=str(exc))
        outcomes.append(item)
        print(json.dumps(item), flush=True)
        if "error" in item:
            break
    out = Path("artifacts/gemini_smoke.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(outcomes, indent=2) + "\n", encoding="utf-8")
    if len(outcomes) != len(CASES) or not all(item.get("matched") for item in outcomes):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
