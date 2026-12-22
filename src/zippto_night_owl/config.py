"""Observation contract and read-only input discovery."""

import os
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Asia/Kolkata")
START = date(2026, 8, 3)
LAUNCH = date(2026, 9, 28)
END = date(2026, 11, 22)
TABLES = ("orders", "customers", "stores", "riders", "experiment_assignment", "cost_rider_by_hour")
REQUIRED = (*(f"{name}.csv" for name in TABLES), "cost_sheet.json", "README.md", "questions.md")


def validate(path: Path) -> Path:
    path = path.expanduser().resolve()
    missing = [
        name for name in REQUIRED if not (path / name).is_file() or not (path / name).stat().st_size
    ]
    if missing:
        raise ValueError(f"Missing or empty inputs under {path}: {', '.join(missing)}")
    return path


def data_path(explicit: str | Path | None = None) -> Path:
    directory = explicit or os.getenv("ZIPPTO_DATA_DIR")
    if directory:
        return validate(Path(directory))
    candidates = [Path("data/raw"), *sorted(Path.cwd().glob("*zippto_night_owl_v*"))]
    matches = [p for p in candidates if (p / "orders.csv").is_file()]
    if len(matches) != 1:
        raise ValueError(f"Specify --data-dir or ZIPPTO_DATA_DIR. Candidates: {matches}")
    return validate(matches[0])
