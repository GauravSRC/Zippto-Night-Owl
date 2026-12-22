from pathlib import Path

from .audit import audit
from .config import data_path
from .storage import connect, dump, inputs, manifest


def run(data_dir=None, output_dir="artifacts"):
    root = data_path(data_dir)
    output = Path(output_dir).resolve()
    if output.is_relative_to(root):
        raise ValueError("Choose an output directory outside the immutable dataset")
    reports = output / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    marker = reports / "manifest.json"
    marker.unlink(missing_ok=True)
    files = inputs(root)
    with connect() as db:
        audit(db, root, output, reports)
    if inputs(root) != files:
        raise ValueError("Input checksums changed during the run")
    dump(marker, manifest(files))
    return reports
