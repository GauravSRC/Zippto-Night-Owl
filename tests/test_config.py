import pytest

from zippto_night_owl.config import REQUIRED, data_path


def test_explicit_directory_precedes_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("ZIPPTO_DATA_DIR", str(tmp_path / "missing"))
    with pytest.raises(ValueError, match="orders.csv"):
        data_path()
    for name in REQUIRED:
        (tmp_path / name).write_text("sample")
    assert data_path(tmp_path) == tmp_path.resolve()
    (tmp_path / "questions.md").write_text("")
    with pytest.raises(ValueError, match="questions.md"):
        data_path(tmp_path)


def test_discovery_is_unambiguous(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ZIPPTO_DATA_DIR", raising=False)
    for directory in ("zippto_night_owl_v1.1", "data/raw"):
        root = tmp_path / directory
        root.mkdir(parents=True)
        for name in REQUIRED:
            (root / name).write_text("input")
        if directory != "data/raw":
            assert data_path() == root.resolve()
    with pytest.raises(ValueError, match="Specify --data-dir"):
        data_path()
    monkeypatch.setenv("ZIPPTO_DATA_DIR", str(root))
    assert data_path() == root.resolve()
