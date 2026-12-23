"""Allow-listed, self-contained dashboard snapshot. No ingestion at serving time."""

from pathlib import Path

from .review import read_json, verify_answers
from .snapshot import QUERIES, SCHEMA, members
from .snapshot import REPORTS as REPORTS
from .snapshot import validate as validate
from .storage import atomic, checksum, dump, prepared, write


def bundle(artifact_dir="artifacts", output_dir="app_data"):
    source = Path(artifact_dir).resolve()
    target = Path(output_dir).resolve()
    if source == target or (target / "orders.csv").exists():
        raise ValueError("Choose a separate deployment directory")
    source_info = read_json(source / "reports/manifest.json")
    if source_info["analysis"] != "phase2":
        raise ValueError("Run phase2 before bundling")
    verify_answers(source)
    existing = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
    if existing - members() - {"bundle.json"}:
        raise ValueError("Choose an empty directory or an existing app bundle")
    (target / "bundle.json").unlink(missing_ok=True)
    with prepared(source) as db:
        db.execute("set threads=1")
        for name, sql in QUERIES.items():
            with atomic(target / f"{name}.parquet") as temp:
                db.sql(sql).write_parquet(str(temp), compression="zstd")
    for name in REPORTS:
        write(target / "reports" / name, (source / "reports" / name).read_text(encoding="utf-8"))
    inventory = {
        name: dict(bytes=(target / name).stat().st_size, sha256=checksum(target / name))
        for name in sorted(members())
    }
    dump(
        target / "bundle.json",
        dict(
            schema=SCHEMA,
            source=source_info["source"],
            source_digest=source_info["code_sha256"],
            files=inventory,
            payload_bytes=sum(f["bytes"] for f in inventory.values()),
        ),
    )
    validate(target)
    verify_answers(target)
    return target
