# Release 21 deployment

Keep the existing app on main with `streamlit_app.py` and `requirements.txt`. The dashboard uses schema 3. Its [allowlist](../src/zippto_night_owl/snapshot.py) contains the same seven Parquet projections plus the original reports and eight new files. The new evidence contains aggregate estimates, a future store-date calendar, the simulated array digest and recorded synthetic evaluation scores. No new customer rows are deployed. The entrypoint reads release metadata directly and uses the same schema contract as the builder. Existing module-refresh tests remain in place.

Check the release number and snapshot prefix printed in Overview against [release metadata](../src/zippto_night_owl/release.json). Open all eight sections and verify the SQL replay, evidence controls, future calendar download and both PDF digests after a deployment. The production checks after publishing are recorded in the handoff, separate from earlier evidence below.

# Existing Streamlit Community Cloud application

[Open Zippto Night Owl](https://zippto-night-owl-india-ai.streamlit.app/) · [Release record](../src/zippto_night_owl/release.json) · [Verification](VERIFICATION.md)

The public app tracks `GauravSRC/Zippto-Night-Owl`, branch `main`, entrypoint `streamlit_app.py`. Keep this deployment and URL. The dashboard runtime uses `requirements.txt` with an editable dashboard and AI install. The entrypoint resolves its own checkout's src first to avoid stale package imports after a source-only push. Local clean testing used Python 3.12 and Streamlit 1.59.2. The release caption prints the Python and Streamlit versions actually serving the page.

## Public observations

On 23 December 2026 at 10:02:23 UTC, a fresh signed-out Chrome session completed all eight sections on dashboard schema 2, snapshot **260dedb40435**. It displayed 173,726 purchases, 29,343 at night and −₹24.36 per night purchase. Detail, spillover, forecast and audit downloads worked. Changing the refund convention, resetting scenarios, running a local query and replaying all twelve SQL answers worked. Both hosted PDF downloads matched the tracked bytes.

At 10:03:06 UTC an additional signed-out session submitted official Q6 to the hosted Gemini route. The model label was gemini-3.5-flash-lite and the evidence showed ₹94.882926 by day and −₹24.363325 at night. This was a live request. Access and quota can change. No private Cloud logs or billing settings were inspected. These observations followed milestone 14. After milestone 15 the hosted traceback identified the new RELEASE import from delivery. The final correction reads release.json directly from the checkout. The release caption can fall back independently of the analytics if metadata is missing. See the final handoff for post-push checks.

## Data and publication

The [dashboard inventory](../app_data/bundle.json) covers seven projected tables and selected summaries. Store references remain for drill-down. Purchase and customer keys are synthetic, with exact placement times, rider data and signup dates excluded. Treat the remaining rows as transaction-level challenge data. [Input checksums](../app_data/reports/manifest.json) and the analytical digest are independent of the [PDF inventory](../reports/publication.json). On page visits the app checks public membership and hashes, then runs cached read-only queries. Only an explicit submitted question may invoke Gemini.

The [README](../README.md) shows a side-by-side rebuild. When deliberately replacing a published snapshot, run `python -m zippto_night_owl bundle --artifact-dir artifacts --output-dir app_data`, synchronize the aggregate reports from the same run, rebuild the documents, update release metadata and verify everything together. Changing measured forecast runtimes changes the digest. Restore the whole snapshot from a single revision if validation fails.

## Maintenance

A sleeping instance may need to wake on first visit. If the checked-out revision does not appear after automatic redeployment, open [Community Cloud](https://share.streamlit.io/), find this existing app and use its menu → Reboot. For private settings use Manage app → Settings → Secrets. Follow [the assistant guide](ASSISTANT.md) to replace a key. Use the free tier only. API access is optional. Never schedule keep-alive traffic or publish raw credentials.

After a push, use a new signed-out browser to compare the version caption and the dashboard inventory, exercise the filters and Report & decision downloads and inspect the workflow for that SHA. A green workflow alone cannot prove that Community Cloud has refreshed.
