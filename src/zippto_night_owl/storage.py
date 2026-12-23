"""File boundaries shared by the CLI, notebook and prepared-data readers."""

import hashlib
import json
import platform
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import NamedTemporaryFile

import duckdb

from . import __version__
from .config import END, LAUNCH, REQUIRED, START, ZONE


@contextmanager
def atomic(target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        yield temp
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


def write(target, content):
    with atomic(target) as temp:
        temp.write_text(content, encoding="utf-8", newline="\n")


def dump(target, obj):
    write(target, json.dumps(obj, indent=2, default=str, ensure_ascii=False) + "\n")


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inputs(root):
    return {
        name: {"bytes": (root / name).stat().st_size, "sha256": checksum(root / name)}
        for name in sorted(REQUIRED)
    }


def installed(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return None


# Include computation and data contracts. UI, distribution and release text evolve separately.
ANALYTICS = frozenset(
    "answers audit benchmarks clean config economics experiment forecast inference longitudinal metrics outlook pipeline robustness scenarios storage".split()
)


def manifest(files):
    package = Path(__file__).parent
    sources = {
        path.relative_to(package).as_posix(): checksum(path)
        for ext in ("py", "sql")
        for path in sorted(package.rglob(f"*.{ext}"))
        if ext == "sql" or path.stem in ANALYTICS
    }
    return {
        "source": "Zippto Night Owl v1.1",
        "files": files,
        "contract": {
            "start": START,
            "launch": LAUNCH,
            "end": END,
            "timezone": ZONE.key,
            "night_hours": [0, 1, 2, 3],
        },
        "version": __version__,
        "analytical_sources": sorted(sources),
        "code_sha256": hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest(),
        "python": platform.python_version(),
        "packages": {
            p: installed(p)
            for p in (
                "duckdb",
                "pandas",
                "pyarrow",
                "numpy",
                "plotly",
                "streamlit",
                "starlette",
                "tzdata",
            )
        },
    }


def connect():
    return duckdb.connect(config={"threads": 2, "TimeZone": "Asia/Kolkata"})


def save_table(db, output, name):
    with atomic(output / f"{name}.parquet") as temp:
        db.table(name).write_parquet(str(temp), compression="zstd")


@contextmanager
def prepared(output_dir="artifacts", names=None):
    """Expose local Parquet relations in an ephemeral DuckDB session."""
    root = Path(output_dir)
    if not (root / "reports/manifest.json").is_file():
        raise FileNotFoundError("No completed build in " + str(root))
    with connect() as db:
        paths = (
            sorted(root.glob("*.parquet"))
            if names is None
            else [root / f"{name}.parquet" for name in names]
        )
        for path in paths:
            if path.stem.isidentifier():
                db.read_parquet(str(path)).create_view(path.stem)
        if names is None and (root / "bundle.json").is_file():
            db.execute(
                "create view delivered as select order_id,customer_id,band,post_launch from order_economics"
            )
        yield db
