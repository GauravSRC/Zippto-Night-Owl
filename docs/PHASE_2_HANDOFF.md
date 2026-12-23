# Phase 2 handoff

> Historical milestone record. See the [current release](../README.md), [deployment](DEPLOYMENT.md) and [submission links](SUBMISSION.md) for current instructions.

The working branch is main. Phase 2 spans commits 6–10 after 3cf706e. The [ledger](ROADMAP.md) reserves five further planned milestones and one necessary correction. The analysis uses the original v1.1 inputs and a 22 November 2026 order cutoff. See the [README](../README.md) for commands.

## What the evidence says

- The [audit](../reports/generated/audit.md) starts with 340,249 rows including 102,224 UTC timestamps and 102,359 noncanonical city spellings. City corrections overlap duplicates and tests. Removing 3,702 duplicate extras and applying the [waterfall](../reports/generated/waterfall.csv) leaves 316,981 delivered purchases. All 10,005 refunds link to their original purchases.
- All [12 SQL answers](../reports/generated/answers.md) retain the original definitions. The [bridge](../reports/generated/bridge.md) has 29,343 night and 144,383 day orders since launch. After ₹2,060,800 across 896 enabled store-nights, the night operating loss is ₹714,893.0512, or ₹24.36 per order. Day contribution is ₹94.88 per order. The full-cash night loss is ₹1,010,511.7096.
- Free night delivery was randomized among users with night access. All 42,000 assigned customers count. The allocation check gave p = 0.339 against a 0.01 flag threshold. No fee exceptions were found. These are diagnostics only. Read the [methods](EXPERIMENT_METHODS.md) and [adjusted results](../reports/generated/experiment.md).
- Night orders per user rose from 13,589 / 20,902 to 15,754 / 21,098. The relative change was +14.85% (95% interval +10.14% to +19.61%). Night variable contribution per assigned user fell by ₹12.73 (95% interval −₹14.35 to −₹11.12). Neither conversion nor gross AOV showed a clear change. Fixed expense is an operating cost shared across groups.
- The [weekly and spillover analysis](../reports/generated/spillover.md) compares each person's weeks 3–8 and 1–2 per-week rates. The night-order contrast fell by 0.01756 per user per week (95% interval −0.02227 to −0.01284). Day orders changed by +0.03263 (−0.02598 to +0.09124). Total eight-week variable contribution changed by −₹7.75 (−₹13.93 to −₹1.57). These exploratory intervals are unadjusted. Night buyers self-select and had higher prior activity. Shared capacity and the mixed policy limit rollout and long-term conclusions.
- The [weekday-mean forecast](../reports/generated/forecast.md) uses all 56 operating dates after [chronological evaluation](FORECAST_METHODS.md). Expected night orders for 23 November–20 December are 14,322.7 with a 95% prediction range of 13,744–14,893. This assumes unchanged coverage and fee mix. Holdout MAE was 10.65 orders per city-day and WAPE 8.35%. Two residual weeks limit interval calibration.

## Rebuild and review

Use Python 3.12. The core run needs neither web packages nor charts. Phase 2 uses the analysis and notebook extras. The isolated dashboard environment retains Streamlit 1.59.2 and Starlette 0.52.1. Development includes both sets. The [Kaggle guide](KAGGLE.md) explains how to supply the immutable SHA, discover inputs and run without a prompt.

Both notebooks ran locally from fresh kernels and replayed all twelve queries. The independent CLI rebuild and notebook use the same package. Forecast runtimes vary. The local review archive is `artifacts/zippto_phase2_review.zip`. Its 46 files include 37 reports, five charts, the shared Plotly script, two Parquets and inventory.json. The inventory lists 23 omitted working tables. Extract together to view offline. The archive omits customer identifiers and excludes the full order and weekly panel tables. Rebuild those from the originals if needed.

[Dashboard publishing](DEPLOYMENT.md) uses the 41-file, 8,068,656-byte schema 2 snapshot under app_data. The runtime includes seven projected tables. It reads precomputed inference and forecasts. The [AI log](AI_USAGE.md) records the earlier missing download in clean-checkout CI and its repair.

## Open checks and scope

**Deployment-ready, manual publication pending.** Streamlit Community Cloud requires sign-in and Create app. No live URL or signed-out verification is available. Confirm the latest snapshot, startup logs, filters, drill-down and downloads in a signed-out session after deployment. The Phase 2 Kaggle Save & Run All also needs an authenticated check.

Stop at milestone 10. Grounded Gemini questions, the break-even simulator, final report, CFO memo, walkthrough and submission checks remain for 11–15. No final business recommendation or submission approval is implied.
