"""Serve only the two prebuilt, digest-checked PDFs."""

from pathlib import Path

from .review import read_json
from .storage import checksum

NAMES = ("Zippto_Night_Owl_CFO_Memo.pdf", "Zippto_Night_Owl_Report.pdf")


def documents(root):
    directory = Path(root) / "reports"
    index = read_json(directory / "publication.json")
    if set(index["pdfs"]) != set(NAMES):
        raise ValueError("Unexpected publication inventory")
    for file in NAMES:
        path = directory / file
        entry = index["pdfs"][file]
        if path.stat().st_size != entry["bytes"] or checksum(path) != entry["sha256"]:
            raise ValueError("PDF verification failed")
    return index


def report_page(root):
    import streamlit as st

    st.subheader("Report & decision")
    try:
        index = documents(root)
    except (OSError, KeyError, ValueError):
        st.error("Restore both verified PDFs and the publication inventory from this revision.")
        return
    st.caption(
        f"Finance and Operations · 28 Sep – 22 Nov 2026 · Published snapshot {index['snapshot'][:12]}"
    )
    st.markdown("### Do not expand free night delivery")
    st.write(
        "The waiver increased night orders while reducing variable contribution per assigned customer. Daytime effects remain uncertain. Evaluate the night footprint separately because both groups had night access."
    )
    for column, name, title, description in zip(
        st.columns(2),
        NAMES,
        ["CFO memo", "Full report"],
        [
            "One page with the decision, three findings, risks and next test.",
            "Methods, operating bridge, experiment, forecast, scenarios and all twelve executed queries.",
        ],
        strict=True,
    ):
        with column.container(border=True):
            st.markdown("#### " + title)
            st.write(description)
            st.download_button(
                "Download " + title + " PDF",
                (root / "reports" / name).read_bytes(),
                name,
                "application/pdf",
                on_click="ignore",
                width="stretch",
            )
    st.caption(
        "The PDFs retain the published scope regardless of local filters and hypothetical inputs."
    )
