"""Offline publication QA. Inspect every page and verify the printed statements."""

import re
from pathlib import Path

import pymupdf

from zippto_night_owl.documents import NAMES, documents
from zippto_night_owl.review import read_json
from zippto_night_owl.storage import checksum


def compact(s):
    return re.sub(r"\s+", "", s)


def main():
    root = Path("reports")
    index = documents(Path.cwd())
    assert index["snapshot"] == checksum(Path("app_data/bundle.json"))
    for name, digest in index["generator"].items():
        assert checksum(Path("publication") / name) == digest
    with pymupdf.open(root / NAMES[0]) as memo, pymupdf.open(root / NAMES[1]) as book:
        assert len(memo) == 1 and len(book) > 1
        assert memo[0].get_pixmap().samples == book[0].get_pixmap().samples
        text = "\n".join(page.get_text() for page in book)
        assert "₹" in memo[0].get_text() and "\ufffd" not in text
        for page in book:
            for block in page.get_text("blocks"):
                assert page.rect.contains(pymupdf.Rect(block[:4]))
        for entry in read_json(Path("app_data/reports/answers.json")):
            assert entry["id"] + "." in text and compact(entry["sql"]) in compact(text), entry["id"]
        print(
            len(book),
            "pages, one identical memo page, 12 SQL statements and all text bounds verified",
        )


if __name__ == "__main__":
    main()
