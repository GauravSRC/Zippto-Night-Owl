# Verification record · 23 December 2026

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
