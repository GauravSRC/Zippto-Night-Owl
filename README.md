# Zippto Night Owl: Economics & Experiment Dashboard

Can midnight to 4 AM grocery orders cover their costs? How much does night ordering differ between users assigned free delivery and control? This India AI Open Data Analyst (Build) project starts with the supplied v1.1 files. See the [analysis contract](docs/METRIC_DEFINITIONS.md), [checklist](docs/CHECKLIST.md) and [commit ledger](docs/ROADMAP.md).

Night contribution was −₹24.36 per order after all enabled store costs, versus ₹94.88 by day. Free-delivery users averaged 0.746706 night orders per assigned user and control averaged 0.650129. See the [experiment analysis](reports/generated/experiment.md), [methods](docs/EXPERIMENT_METHODS.md) and [AI assistance log](docs/AI_USAGE.md).

The estimated gain of 14.85% in night orders per user came with ₹12.73 less night variable contribution per assigned customer. The [forecast as of 22 November 2026](reports/generated/forecast.md) projects 14,322.7 night orders over four weeks if the observed mix continues. See the [Phase 2 handoff](docs/PHASE_2_HANDOFF.md) for uncertainty, limits and next steps.

**Deployment-ready, manual publication pending.** [Community Cloud setup](docs/DEPLOYMENT.md) requires Streamlit sign-in.

## Local setup

Use Python 3.12 from the checkout root. In PowerShell run

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-dev.txt
& $py -m zippto_night_owl doctor --data-dir ".\1797833337810-zippto_night_owl_v1.1"
& $py -m zippto_night_owl phase2 --output-dir artifacts
& $py -m pytest -q
& $py -m ruff check src tests notebooks streamlit_app.py
& $py -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

On Linux use `python3.12 -m venv .venv` and substitute `.venv/bin/python` for `& $py`. For core only, install with `python -m pip install .` and use the `run` command. The offline analysis uses `python -m pip install ".[analysis,notebook]"`. Only the dashboard extra needs Streamlit and Starlette.

## Local dashboard and notebook

Open [localhost:8501](http://localhost:8501) while Streamlit runs. Choose Dark for the navy palette, Light or System from the top-right menu. The Overview defaults to the eight post-launch weeks. Select a city, store, week or date range, time band and assignment. Inspect delivered orders searches the selection and shows up to 100 matches. Use Reset to restore defaults.

Experiment displays the full randomized population and [weekly](reports/generated/weekly.md) and [spillover](reports/generated/spillover.md) comparisons. Forecast shows conditional city and combined demand, prediction intervals and the holdout comparison. Data Quality explains corrections and exclusions. Questions & SQL keeps official populations fixed, with search, replay and downloads. The dashboard reads prepared files and caches results by manifest digest. To read a custom output directory set `$env:ZIPPTO_ARTIFACTS` before starting Streamlit. Rebuild first for the real-data integration tests.

Use the [foundation](notebooks/01_foundation.ipynb) or standalone [Phase 2 notebook](notebooks/02_experiment_forecast.ipynb) with the local .venv kernel or follow the [Kaggle guide](docs/KAGGLE.md). Run 02 last for the complete local dashboard and artifacts/zippto_phase2_review.zip. No API key or cloud services are required for local analysis.

The source of truth is the shared [Python package](src/zippto_night_owl) and its [SQL models](src/zippto_night_owl/sql/models). The CLI and notebook call the same pipeline. A clean checkout can run the dashboard from the checked-in [deployment snapshot](docs/DEPLOYMENT.md) without access to the original inputs.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

## Rebuild and inspect

The phase2 command rebuilds all Parquet tables in `artifacts/`. Its `reports/` subdirectory contains the compact review files. To regenerate the tracked [raw audit](reports/generated/audit.md) and related summaries from the checkout, run

```powershell
& $py -m zippto_night_owl phase2 --output-dir artifacts
if ($LASTEXITCODE -eq 0) {
    & $py -m zippto_night_owl bundle --artifact-dir artifacts --output-dir app_data
    Copy-Item artifacts/reports/* reports/generated/
}
```

The manifest records input hashes, package code digest, calendar and environment. A second checksum pass precedes the analysis manifest and the review ZIP. Raw tables retain text and one-based data record numbers. Review flags overlap. Large GMV and long delivery times stay in the analysis.

## Review the economics

Read the [12 answers and executed queries](reports/generated/answers.md), [financial bridge](reports/generated/bridge.md) and [refund assumptions](docs/METRIC_DEFINITIONS.md). Q12 preserves the original point estimate.

To reproduce any answer from Parquet, use the installed SQL resources in an in-memory DuckDB connection.

```python
from zippto_night_owl.answers import query
from zippto_night_owl.storage import prepared

with prepared("artifacts") as db:
    path, sql = query(6)
    print(db.sql(sql).fetchall())
```

Keep all nine supplied files together and unchanged. The doctor checks presence and nonempty files. The explicit directory wins over the optional shell variable `ZIPPTO_DATA_DIR`, then discovery looks under `data/raw` or a single extracted `*zippto_night_owl_v*` directory. No automatic downloads. The example environment file documents shell settings and is never auto-loaded. Leave future optional `GEMINI_API_KEY` and `GEMINI_MODEL` empty. Keep credentials, data and local builds out of version control.
