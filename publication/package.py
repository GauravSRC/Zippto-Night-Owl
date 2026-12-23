"""Assemble only reviewed, aggregate evidence from this checkout."""

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from zippto_night_owl.bundle import REPORTS, validate
from zippto_night_owl.delivery import EXTRA
from zippto_night_owl.documents import NAMES, documents
from zippto_night_owl.review import read_json, verify_answers
from zippto_night_owl.storage import atomic, checksum, manifest

GUIDES = (
    "AI_USAGE",
    "EVALUATION",
    "ROUTING_STUDY",
    "ROBUSTNESS",
    "FORECAST_EXTENSION",
    "OUTLOOK",
    "ASSISTANT",
    "DEPLOYMENT",
    "EXPERIMENT_METHODS",
    "FORECAST_METHODS",
    "KAGGLE",
    "METRIC_DEFINITIONS",
    "PUBLICATION",
    "SUBMISSION",
    "VERIFICATION",
    "WALKTHROUGH",
)


def build():
    root = Path.cwd()
    snap = root / "app_data"
    report_dir = root / "reports"
    public = documents(root)
    metadata = root / "src/zippto_night_owl/release.json"
    release = read_json(metadata)
    index = validate(snap)
    if not (
        public["snapshot"] == checksum(snap / "bundle.json") == release["snapshot"]
        and index["source_digest"] == manifest({})["code_sha256"] == public["analysis"]
        and verify_answers(snap) == 12
    ):
        raise ValueError("Publication and snapshot provenance differ")
    paths = [
        root / "README.md",
        root / "evaluation/cases.v1.jsonl",
        *(
            root / "evaluation/results" / file
            for file in (
                "development_mock.json",
                "evaluation_mock.json",
                "evaluation_live.json",
                "references.json",
            )
        ),
        metadata,
        root / "pyproject.toml",
        root / "requirements.txt",
        root / "requirements-dev.txt",
        root / "notebooks" / "02_experiment_forecast.ipynb",
        report_dir / "publication.json",
        snap / "bundle.json",
        *(root / "docs" / (name + ".md") for name in GUIDES),
        *(report_dir / name for name in NAMES),
        *(report_dir / "generated" / name for name in (*REPORTS, *EXTRA)),
    ]
    for name in REPORTS:
        if checksum(snap / "reports" / name) != checksum(report_dir / "generated" / name):
            raise ValueError("Report mismatch " + name)
    files = {
        p.relative_to(root).as_posix(): {"bytes": p.stat().st_size, "sha256": checksum(p)}
        for p in paths
    }
    inventory = {
        "release": release,
        "purpose": "Aggregate review, publication and verification evidence",
        "omissions": [
            "Original inputs, customer rows and all Parquet tables",
            "Credentials, environment files, caches and build outputs",
            "Runtime app, Python sources and HTML charts. Use the linked repository and the separate Phase 2 export.",
        ],
        "files": files,
    }
    target = root / "artifacts/zippto_final_review.zip"
    with atomic(target) as temp:
        with ZipFile(temp, "w", ZIP_DEFLATED) as z:
            for name in files:
                z.write(root / name, name)
            z.writestr("inventory.json", json.dumps(inventory, indent=2) + "\n")
        with ZipFile(temp) as z:
            if z.testzip() or set(z.namelist()) != {"inventory.json", *files}:
                raise ValueError("Invalid review ZIP")
            for path, attrs in files.items():
                if hashlib.sha256(z.read(path)).hexdigest() != attrs["sha256"]:
                    raise ValueError("Archive checksum mismatch")
    return target


if __name__ == "__main__":
    path = build()
    print(path, path.stat().st_size, checksum(path))
