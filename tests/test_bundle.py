import shutil
from pathlib import Path

import pytest

from zippto_night_owl.bundle import validate
from zippto_night_owl.metrics import Filters, details, overview
from zippto_night_owl.review import verify_answers

ROOT = Path(__file__).parents[1]
PUBLIC = ROOT / "app_data"


def test_public_bundle(tmp_path):
    index = validate(PUBLIC)
    assert verify_answers(PUBLIC) == 12
    assert index["payload_bytes"] < 25_000_000
    assert not any("raw_" in k for k in index["files"])
    assert len(details(PUBLIC, Filters())) == 100
    for f in [
        Filters(),
        Filters(group="free_delivery", band="Night", city="Mumbai", store="SMUM00"),
    ]:
        public = overview(PUBLIC, filters=f)[0]
        assert public["assigned_users"] > 0
        if (ROOT / "artifacts/order_economics.parquet").exists():
            assert public == overview(ROOT / "artifacts", filters=f)[0]
    bad = tmp_path / "bad"
    shutil.copytree(PUBLIC, bad)
    (bad / "issues.parquet").write_bytes(b"broken")
    with pytest.raises(ValueError, match="Invalid bundle member"):
        validate(bad)
