# Release verification · 24 December 2026 IST

## Scope of the evidence

The reviewed starting point is [12eb24c](https://github.com/GauravSRC/Zippto-Night-Owl/commit/12eb24cec995ae72b8268e808ad8486ff43a3781). Its [CI run](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51306031445) passed 40 tests and skipped the two private integrations. The supplied completion record reports 42 local passes. The supplied Kaggle execution covers that revision only. The pre-enhancement host showed Python 3.14.11 and Streamlit 1.59.2.

| Revision | Verified Actions run | Passed | Expected skips | Signed-out view |
|---|---|---:|---:|---|
| e8577a1 | [Routing](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51425711645) | 46 | 2 | Ask the data |
| 7051890 | [Forecast](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51425985197) | 49 | 2 | Forecast |
| 6ceaa30 | [Outlook](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51426429109) | 51 | 2 | Scenarios |
| 58b2f54 | [Robustness](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51426993335) | 53 | 2 | Experiment |

Use the [workflow](https://github.com/GauravSRC/Zippto-Night-Owl/actions/workflows/verify.yml) filtered to the final SHA for post-push status. The final handoff records the exact run and deployed snapshot after publication. The two clean-run skips are intentional. They require the original inputs and local Phase 2 export. Both run after a private build.

## Release 21

- The [evaluation card](EVALUATION.md) separates internal numerical checks, retrospective forecasts, actual and hypothetical routes, the conditional business projection and exploratory inference.
- The [trial ledger](ROUTING_STUDY.md) keeps the original failure on R41, an interrupted Windows write, provider errors, pre-screened inputs, timestamps where available and paired numerators. The release fixes the “since launch” regression without retrospectively revising the first scores.
- Both the 3.12 and 3.14 checks include leakage tests, independent accounting, the interaction family, all download registrations, and entrypoint refresh with stale module interfaces. Precomputed summaries keep statistical fitting out of serving.
- Use the [notebook guide](KAGGLE.md) for the new detached CPU run. Verify the imported paths printed by the notebook. No authenticated run of release 21 on Kaggle is claimed.

### Local release checks

- The local 3.12 suite passed 57 tests including both private integrations. Ruff and dependency checks passed. Both templates ran with fresh local kernels. Notebook 01 ran ten cells, notebook 02 ran nine. Both replayed 12 answers. The new Phase 2 ZIP was rebuilt once more after the release metadata update.
- All nine original file digests matched 12eb24c. The rebuilt answers, bridge, audit, effects, spillover and novelty JSONs matched that publication. The regenerated snapshot `69ca3c70315d` uses schema 3. This release retains seven Parquet projections and adds eight evidence files.
- The report contains 19 pages. Extraction recovered all twelve statements. The standalone memo matches page one pixel for pixel. Rendered checks covered the memo, the four new evaluation pages and the final SQL page. The [publication index](../reports/publication.json) has both document hashes.
- Two separate Python 3.14.11 environments passed dependency checks. The browser environment imported the clean checkout with Streamlit 1.59.2 and DuckDB 1.5.6 and no statsmodels. The clean 3.14 suite passed 55 tests with both expected private skips. A signed-out local Chrome session exercised all eight sections, the SQL replay, custom dates, store and assignment filters, keyboard changes to fees and the deterministic assistant. A test script mistakenly expected 50.21 orders per store-night. Correcting the check to the independently verified 50.14 restored the scenario check without changing the model. All eight new evidence downloads and both PDFs worked. The 390-pixel and desktop checks showed zero horizontal overflow in the decision view. Dark and light themes were checked with reduced motion.

## Earlier verification notes

## Verification record · 23 December 2026

## Private source and local build

Python 3.12.3 on Windows. The doctor found nine inputs. All nine SHA-256 values matched the previous source manifest. A complete phase2 rebuild, the deployment projection and the twelve SQL replays passed. The separate analysis environment imported the calculation package without Streamlit, Starlette or ReportLab. The notebook installers request only analysis and notebook dependencies. Authenticated Kaggle execution remains a separate user check.

The full local suite at milestone 14 passed 41 tests, including both local integrations. Pip check and Ruff passed. The user and weekly totals agree. The 42,000 assigned users include 4,420 nonbuyers and their balanced panel has 336,000 rows. See [regression checks](../tests/test_regression.py), [release checks](../tests/test_release.py), [answers](../reports/generated/answers.md) and [both accounting conventions](../reports/generated/bridge.md). Fixed costs remain when the fixture has no purchases.

## Isolated checkout and public files

A separate Python 3.12 environment installed the dashboard and AI dependencies from a tracked snapshot with no original data, local artifacts or API key. Package checks, all 12 queries and the document inventory passed. A separate test pass on that snapshot before the last two cross-view tests had 37 passes and two expected skips. Clean CI skips only the private v1.1 integration and the locally built Phase 2 ZIP integration. The test names and reasons are printed with pytest -rs.

Chrome on the isolated app verified Night, Day, Mumbai, SMUM00, week 2, control, a custom 28–30 September interval, prelaunch Night with no purchases, reset, detail CSV, a ₹1 fee increment and reset, the disabled Gemini action and local Q6, plus both PDF downloads. The 390-pixel view had zero horizontal overflow. Dark and light backgrounds changed with the browser setting. Provider errors were simulated in tests.

The public GitHub PDF view and raw URLs returned HTTP 200. Both raw files matched the local digests. The report check verified 15 pages, a one-page standalone memo, identical opening page pixels, each printed SQL statement, INR extraction and page bounds. Memo, audit, assignment, weekly chart and dense SQL pages were visually inspected.

## Live services

The existing signed-out Streamlit app initially showed snapshot 96325b661a71 and passed Night and SQL replay checks. After the additions, the public traceback stopped at the scenario_view import. The fix in milestone 14 loads checkout source first and installs the project in editable mode. See the [deployment record](DEPLOYMENT.md) for subsequent observations. No private Cloud logs were inspected.

The [assistant record](ASSISTANT.md) separates three live local Gemini requests from offline dispatch, mock failures and hosted credential status. No key is required to serve the reports or examples. The [AI log](AI_USAGE.md) records actual implementation mistakes.

[Milestone 11 CI](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51301326941), [milestone 12 CI](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51301698157) and [milestone 13 CI](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51302997751) succeeded. Check the [latest workflow](https://github.com/GauravSRC/Zippto-Night-Owl/actions/workflows/verify.yml) against the exact revision you are using.

## Release checks

[Milestone 14 CI](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51304341387) passed and the anonymous app recovered after the import change. The eight-section browser check and hosted Gemini example are in [the deployment record](DEPLOYMENT.md). Both revised notebooks completed on fresh local kernels. Their outputs reproduced twelve answers with unchanged input hashes.

[Milestone 15 CI](https://github.com/GauravSRC/Zippto-Night-Owl/actions/runs/51305353288) passed with 39 tests and two expected skips. Three subsequent signed-out visits encountered an ImportError for the release caption. The correction removes the new import dependency and exercises refresh with an earlier module interface in [test_release.py](../tests/test_release.py). This distinguishes the earlier successful eight-section check from the later release verification.
