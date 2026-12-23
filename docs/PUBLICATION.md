# Rebuild the public documents

Use the checkout root and a separate Python 3.12 environment. Installation of the report extra supplies ReportLab, the Roboto typefaces and PyMuPDF. The hosted app serves the checked-in files directly.

```powershell
python -m pip install -e ".[report]"
python -m publication.report
python -m publication.check
```

[Report source](../publication/report.py) reads the validated public snapshot, queries the shared scope and scenario modules and verifies the twelve saved queries. [Layout](../publication/layout.py) draws selectable vector text, tables and graphics. A single memo function builds both the standalone memo and the first page. Bookmarks navigate the complete report. The [publication index](../reports/publication.json) records generator checksums, analytical digest, snapshot hash and both file sizes and digests. It lives outside the strict dashboard data directory.

The input manifest identifies calculation sources and input files independently of presentation and release wording. Snapshot 260dedb40435 keeps the measured point-model runtimes from the existing local build. An independent rebuild matched all numerical outputs after excluding elapsed-time fields. Runtime and dependency changes can change the public digest. Run generation again when deliberately replacing the snapshot.

The check extracts every printed query and label, verifies the INR glyph, table text bounds, PDF digests and a pixel comparison of the two memo copies. For a new release, also inspect representative rendered pages at normal zoom. The output PDFs are [the report](../reports/Zippto_Night_Owl_Report.pdf) and [the CFO memo](../reports/Zippto_Night_Owl_CFO_Memo.pdf).

Run `python -m publication.package` to write `artifacts/zippto_final_review.zip`. This checks the application, generator and report digests and packages only the named aggregate reports, publication files, review guides, notebook and reproduction metadata. Its inventory identifies excluded runtime inputs and verifies each included file. The existing Phase 2 archive remains available separately with five offline charts and two review tables.
