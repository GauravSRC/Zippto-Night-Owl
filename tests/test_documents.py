from pathlib import Path

from streamlit.testing.v1 import AppTest

from zippto_night_owl.documents import NAMES, documents
from zippto_night_owl.storage import checksum

ROOT = Path(__file__).parents[1]


def test_public_documents(monkeypatch):
    index = documents(ROOT)
    assert index["snapshot"] == checksum(ROOT / "app_data/bundle.json")
    for f in NAMES:
        assert (ROOT / "reports" / f).read_bytes().startswith(b"%PDF-")
    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(ROOT / "app_data"))
    page = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=50).run()
    page.button_group(key="section").set_value("Report & decision").run()
    assert not page.exception and not page.error
    assert len(page.get("download_button")) == 2
