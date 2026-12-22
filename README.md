# Zippto Night Owl: Economics & Experiment Dashboard

Can midnight to 4 AM grocery orders cover their costs? How much does night ordering differ between users assigned free delivery and control? This India AI Open Data Analyst (Build) project starts with the supplied v1.1 files. See the [analysis contract](docs/METRIC_DEFINITIONS.md), [checklist](docs/CHECKLIST.md) and [commit ledger](docs/ROADMAP.md).

## Local setup

Use Python 3.12 from the checkout root. In PowerShell run

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-dev.txt
& $py -m zippto_night_owl doctor --data-dir ".\1797833337810-zippto_night_owl_v1.1"
& $py -m zippto_night_owl run --output-dir artifacts
& $py -m pytest -q
& $py -m ruff check .
```

On Linux use `python3.12 -m venv .venv` and substitute `.venv/bin/python` for `& $py`. For runtime only, install with `python -m pip install .`.

## Rebuild and inspect

The run command rebuilds Parquet tables in `artifacts/`. Its `reports/` subdirectory contains the compact review files. To regenerate the tracked [raw audit](reports/generated/audit.md) and related summaries from the checkout, run

```powershell
& $py -m zippto_night_owl run --output-dir artifacts
if ($LASTEXITCODE -eq 0) { Copy-Item artifacts/reports/* reports/generated/ }
```

The manifest records input hashes, package code digest, calendar and environment. It is written last after a second checksum pass. Raw tables retain text and one-based data record numbers. Review flags overlap. Large GMV and long delivery times stay in the analysis.

## Review the economics

Read the [12 answers and executed queries](reports/generated/answers.md), [financial bridge](reports/generated/bridge.md) and [refund assumptions](docs/METRIC_DEFINITIONS.md). The free-delivery comparison is a descriptive estimate pending inference.

To reproduce any answer from Parquet, use the installed SQL resources in an in-memory DuckDB connection.

```python
from zippto_night_owl.answers import query
from zippto_night_owl.storage import prepared

with prepared("artifacts") as db:
    path, sql = query(6)
    print(db.sql(sql).fetchall())
```

Keep all nine supplied files together and unchanged. The doctor checks presence and nonempty files. The explicit directory wins over the optional shell variable `ZIPPTO_DATA_DIR`, then discovery looks under `data/raw` or a single extracted `*zippto_night_owl_v*` directory. No automatic downloads. The example environment file documents shell settings and is never auto-loaded. Leave future optional `GEMINI_API_KEY` and `GEMINI_MODEL` empty. Keep credentials, data and local builds out of version control.
