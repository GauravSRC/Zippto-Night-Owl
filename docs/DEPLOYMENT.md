# Streamlit Community Cloud

## Runtime data

Build from the original Zippto Night Owl v1.1 challenge inputs in an analysis environment. Retain the files in their original directory. From the repository root run

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m zippto_night_owl phase2 --output-dir artifacts
& $py -m zippto_night_owl bundle --artifact-dir artifacts --output-dir app_data
```

The [inventory](../app_data/bundle.json) lists the payload's sizes and SHA-256 digests. The [analysis manifest](../app_data/reports/manifest.json) records the source file checksums, package digest, calendar and software versions. The separate reviewer ZIP cannot serve the dashboard.

Only seven projections and selected report files go into the runtime package. Order references and customer join keys are replaced with consistent synthetic references to the real observations. Store IDs are retained for drill-down. No customer identifiers from the source, exact timestamps, raw audit tables, rider records or signup dates are published in the bundle. Pseudonymized rows still describe transactions. The public version assumes the supplied challenge data may be used for this dashboard.

A clean checkout uses app_data. An existing local artifacts/reports/manifest.json or explicit ZIPPTO_ARTIFACTS selects local files. The app validates public file membership and checksums before loading. Read-only DuckDB queries and report reads are cached by snapshot. Public page visits never rebuild the pipeline. A missing snapshot requires restoring the whole bundle from the same revision. A hibernating free instance may need to wake on the first visit.

## Publish and check

Use the [Community Cloud workspace](https://share.streamlit.io/) and [deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). Sign in with an authorized GitHub account, enable access to the public repository if prompted and create an app from existing code.

| Setting | Value |
|---|---|
| Repository | GauravSRC/Zippto-Night-Owl |
| Branch | main |
| Main file | streamlit_app.py |
| Python under Advanced settings | 3.12 |
| Visibility | Public |
| Requirements | requirements.txt installs the dashboard extra |
| Secrets | None |

Select Deploy on the free service. Record the actual URL and revision. Open a new signed-out browser, confirm no login, inspect cold-start logs and compare the snapshot prefix against the SHA-256 of app_data/bundle.json. Check 173,726 default purchases, 29,343 at night and −₹24.36 per night purchase. Check a city, store, week, group, detail download and SQL replay. Recheck after subsequent pushes. Do not schedule wake-up requests.

## Phase 2 publication status

**Deployment-ready, manual publication pending.** After the ninth push, the Community Cloud workspace required sign-in. No authenticated publishing session or existing public URL was available. The repository had no listed deployment. Sign in, choose **Create app** and **Yup, I have an app**, use the settings above and select **Deploy**. Verify the final main revision before sharing its actual URL. No remote cold start, anonymous session or server log review has been completed.

The ninth revision's CI run caught a missing Experiment download. Schema 2 includes spillover.csv and the precomputed forecast. Check for dashboard schema 2 and snapshot **96325b661a71** on this revision. Open Experiment and download spillover.csv, then Forecast and download forecast_weekly.csv. Confirm the four-city estimate of 14,322.7 orders and the 22 November cutoff. Rebuilding the analysis measures fresh execution times and changes the snapshot digest. For a new build use the prefix of its own bundle.json checksum.
