"""Exercise portable notebook helpers without installing anything in the test kernel."""

import ast
from pathlib import Path

import nbformat
import pytest

from zippto_night_owl.config import REQUIRED, data_path


@pytest.mark.parametrize("filename", ["01_foundation.ipynb", "02_experiment_forecast.ipynb"])
def test_discovery_and_ref(tmp_path, filename):
    nb = nbformat.read(Path(__file__).parents[1] / "notebooks" / filename, as_version=4)
    nbformat.validate(nb)
    ns = {"REQUIRED": REQUIRED, "data_path": data_path, "Path": Path}
    for cell in nb.cells:
        if cell.cell_type == "code":
            code = ast.parse(cell.source)
            assert not any(
                isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "input"
                for n in ast.walk(code)
            )
            for node in code.body:
                if isinstance(node, ast.FunctionDef) and node.name in {"discover", "checkout"}:
                    exec(compile(ast.Module([node], type_ignores=[]), "notebook", "exec"), ns)
    import re

    ns["re"] = re
    with pytest.raises(ValueError, match="commit SHA"):
        ns["checkout"](tmp_path, "main")
    (tmp_path / "orders.csv").write_text("incomplete")
    with pytest.raises(FileNotFoundError, match="Attach"):
        ns["discover"](tmp_path)
    for i in range(2):
        folder = tmp_path / "dataset" / str(i) / "nested"
        folder.mkdir(parents=True)
        for file in REQUIRED:
            (folder / file).write_text("sample")
        if not i:
            assert ns["discover"](tmp_path) == folder
    with pytest.raises(ValueError, match="DATA_DIR"):
        ns["discover"](tmp_path)
    assert ns["discover"](tmp_path, folder) == folder
