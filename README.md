# Zippto Night Owl

[Live dashboard](https://zippto-night-owl-india-ai.streamlit.app/) · [Full report](https://github.com/GauravSRC/Zippto-Night-Owl/blob/main/reports/Zippto_Night_Owl_Report.pdf) · [One-page CFO memo](https://github.com/GauravSRC/Zippto-Night-Owl/blob/main/reports/Zippto_Night_Owl_CFO_Memo.pdf) · [Download PDF](https://raw.githubusercontent.com/GauravSRC/Zippto-Night-Owl/main/reports/Zippto_Night_Owl_Report.pdf)

**Should Zippto expand free night delivery, and can the night service cover its costs?** This India AI Open Data Analyst (Build) project uses the supplied Zippto Night Owl v1.1 files. The [official answers](reports/generated/answers.md), [operating bridge](reports/generated/bridge.md) and [experiment](reports/generated/experiment.md) answer different parts of that decision.

[Evaluation card](docs/EVALUATION.md) · [Forecast tests](docs/FORECAST_EXTENSION.md) · [Four-week outlook](docs/OUTLOOK.md) · [Robustness](docs/ROBUSTNESS.md) · [Assistant trials](docs/ROUTING_STUDY.md)

## Decision

Keep paid delivery as the reference and test a narrower offer before increasing the subsidy. Evaluate the operating footprint separately. Customers in both randomized groups could shop at night.

| Evidence | Finding |
|---|---|
| Operating accounts | 29,343 night purchases lost ₹24.36 per order after 896 enabled store-nights. Day earned ₹94.88 per order. |
| Fee offer | Among 42,000 assigned customers, night frequency rose 14.85% (95% interval 10.14% to 19.61%). Night variable contribution fell ₹12.73 per user (95% interval −₹14.35 to −₹11.12). |
| Persistence and spillover | The incremental frequency effect weakened. Daytime gains remain uncertain. Total variable contribution fell an estimated ₹7.75 per user in an exploratory contrast. |
| Conditional scenario | At the observed margin, 50.14 orders per store-night cover expense compared with 32.75 observed. Changing fees could also change demand. |
| Forecast | As of 22 Nov 2026, expected night demand for 23 Nov – 20 Dec was 14,322.7 orders with a conditional 95% range of 13,744–14,893. Observed holdout coverage was 91.07%. |

At forecast volume and unchanged city margins, **448 future store-nights imply a ₹373,629 operating loss** or ₹517,949 under full-cash refunds. Holding volume fixed, the primary shortfall is ₹26.09 per delivery. The adjusted total variable contribution effect is −₹7.37 per assigned user. None of four adjusted interaction tests supports a targeting claim. Test a capped discount prospectively with margin, service and refund criteria.

The source leaves goods recovery after refunds unspecified. Primary accounting deducts refunds before applying goods margin. Deducting full cash after margin increases the night loss from ₹714,893.05 to ₹1,010,511.71. Eight weeks, shared stores and a mixed-policy experiment limit long-run conclusions. Buyer associations cannot establish habit formation. The forecast assumes unchanged policy and capacity.

## Explore

- **Overview** selects city, store, hour band, week or inclusive dates and assignment. Inspect up to 100 purchases, download results and reset. The summary defaults to 28 September – 22 November, with 173,726 purchases.
- **Experiment** keeps the full intent-to-treat population and shows baseline balance, uncertainty, novelty and daytime spillover. **Forecast** compares five models over three retrospective horizons and displays city and combined ranges.
- **Scenarios** changes demand, incremental fee, rider expense and store costs under either accounting convention. **Report & decision** serves the verified PDFs.
- **Ask the data** routes aggregate questions and shows evidence. **Data Quality** explains the cleaning waterfall and city corrections. **Questions & SQL** keeps all twelve official populations fixed and replays the queries.

## Run the dashboard without private data

Use Python 3.12 in the checkout root. For PowerShell run

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Open [localhost:8501](http://localhost:8501). A clean checkout reads [app_data](app_data/bundle.json), which contains seven compact projections and allowlisted summaries. The runtime validates the snapshot and caches queries. It never trains a model, generates a PDF or processes raw events during page visits. A completed local artifacts directory takes precedence. To force the published snapshot set `$env:ZIPPTO_ARTIFACTS = (Resolve-Path app_data).Path` before starting the app.

## Implementation and definitions

The [Python pipeline](src/zippto_night_owl/pipeline.py) validates nine inputs. [DuckDB models](src/zippto_night_owl/sql/models) build canonical purchases, refunds, store calendars, economics and assigned-customer panels. The [shared query layer](src/zippto_night_owl/metrics.py) reads Parquet. Streamlit, the notebooks, the assistant and the offline report generator consume shared calculations or their validated outputs.

Classify the original placement in Asia/Kolkata. Night includes midnight and excludes 04:00. Launch is 28 Sep 2026 at midnight. Count delivered non-test parents once. Linked refunds follow the parent. Gross AOV uses gross purchase value. On-time includes the promised minute. Repeat counts buyers with at least two purchases among buyers selected over the whole range. The independent calendar preserves expense on empty nights. See [metric definitions](docs/METRIC_DEFINITIONS.md), [experiment methods](docs/EXPERIMENT_METHODS.md) and [forecast methods](docs/FORECAST_METHODS.md).

## Rebuild and verify

Keep the original unmodified files together. Supply `--data-dir`, set `ZIPPTO_DATA_DIR`, or use a single extracted dataset folder. From the root, with the same virtual environment, run

```powershell
$py = ".\.venv\Scripts\python.exe"
$data = ".\1797833337810-zippto_night_owl_v1.1"
& $py -m pip install -r requirements-dev.txt
& $py -m pip install -e ".[report]"
& $py -m pip check
& $py -m zippto_night_owl doctor --data-dir $data
& $py -m zippto_night_owl phase2 --data-dir $data --output-dir artifacts
& $py -m zippto_night_owl bundle --artifact-dir artifacts --output-dir artifacts/rebuilt_app_data
& $py -m publication.report
& $py -m publication.check
& $py -m publication.package
& $py -m ruff check src tests publication notebooks streamlit_app.py
& $py -m pytest -q -rs
```

On Linux use `python3.12 -m venv .venv` and substitute `.venv/bin/python` for `& $py`. The example keeps the rebuilt snapshot separate from the published app_data. Model timing and environment metadata can change hashes between runs. Publication reads the checked snapshot. See the [publication guide](docs/PUBLICATION.md) for source, regeneration and integrity checks.

The core install `python -m pip install .` supports `python -m zippto_night_owl run`. CPU-only analysis uses `python -m pip install ".[analysis,notebook]"`. [Notebook 02](notebooks/02_experiment_forecast.ipynb) independently runs the analysis and outputs `artifacts/zippto_phase2_review.zip`. Follow [Kaggle instructions](docs/KAGGLE.md) to pin the final revision. The aggregate-only handoff is `artifacts/zippto_final_review.zip`. Local datasets, secrets, build products and ZIPs stay outside Git.

## Optional Gemini routing

The official google-genai SDK loads only on submission. Keep private settings in process variables or ignored `.streamlit/secrets.toml` locally and Community Cloud Secrets for hosting. Environment values take precedence. The project does not auto-load .env.

```toml
GEMINI_API_KEY = "REPLACE_PRIVATELY"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

Google lists [standard free-tier input and output](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite#pricing). Check your project's access and quota. Each submitted question can request one structured route. Only validated application operations produce results. Avoid sensitive content. Missing credentials, quota limits and provider errors leave deterministic local examples available. No paid fallback is configured. See [assistant limits, evidence and smoke command](docs/ASSISTANT.md).

## Evidence and handoff

[Verification record](docs/VERIFICATION.md) · [Current workflow runs](https://github.com/GauravSRC/Zippto-Night-Owl/actions/workflows/verify.yml) · [AI judgment log](docs/AI_USAGE.md) · [20-minute walkthrough](docs/WALKTHROUGH.md) · [Deployment](docs/DEPLOYMENT.md) · [Checklist](docs/CHECKLIST.md) · [Submission links](docs/SUBMISSION.md) · [Commit ledger](docs/ROADMAP.md)

Clean CI does not have the original v1.1 inputs or local Phase 2 archive. The two corresponding integration checks run after the private build. The remaining public checks validate the deployment bundle, reports, SQL, statistical fixtures and UI without an API key.
