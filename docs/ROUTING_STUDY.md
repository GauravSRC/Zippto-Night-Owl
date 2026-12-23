# Question routing study · v1

The synthetic [fixture](../evaluation/cases.v1.jsonl) was drafted with AI before changing the validator. It has no independent human adjudication. Its SHA-256 is `a04abfa8f9084811230ebf4efc761489b76483e733df3e76dca3322c43682ce8`. Each line gives an ID, wording group, partition, desired behavior, allowed request alternatives and a hypothetical provider output. Near duplicates stay together. R01–R30 are development examples including the reported risks. R31–R60 are the locked comparison. Default normalization uses the published operating calendar, all arms, cities and bands unless restricted by intent. The evaluation runner resolves these defaults for both systems.

Compare the routing, screening, validation and dispatcher at 12eb24c to the candidate. Review only development outputs before freezing the candidate. Score both on the same locked cases once. If any follow-up runs are needed, label them retests. Include even the difficult cases. Failed calls remain failures. Report unattempted cases separately, with paired denominators and full partition size. A scope omission can produce a plausible but incorrect answer. Check intended operation and scope separately from numerical fidelity.

1. Cross-check the expected routes and returned fields against published artifacts, fixed SQL, an alternative aggregation over the deployment projection and small synthetic tests.
2. Supply identical hypothetical JSON to both validation pipelines. Some deliberately omit a filter. These measure handling of those injected routes, never Gemini accuracy.
3. Send only the frozen synthetic questions to Gemini when authorized. Use uncached, alternating baseline/candidate order, one request per eligible question and version, a bounded call budget, pacing and stop on quota. A local screen may answer or decline without a provider attempt. No stored visitor questions, credential material or provider response bodies. Record attempts, error types and timing. The earlier smoke cases are separate.

A correct task requires the expected clarification or refusal, or an accepted route with matching operation, metric, scope, numerical answer and traceable evidence. Evidence means populated scope, definition, proof, provenance, source and classification fields. Correct operation and scope use all supported questions as the denominator. Coverage counts any returned analytical answer. False refusals count a decline or clarification on a supported question. Numeric checks condition on correctly understood answers. Unsupported handling is scored by behavior. Provider errors, unrun pairs and pre-provider screening are reported separately. No thresholds or overall contest score are assumed.

## First results

| Test | Original | Candidate |
|---|---:|---:|
| Development mock tasks | 18/30 | 29/30 |
| Locked mock tasks | 19/30 | 29/30 |
| Locked supported answers | 17/18 | 17/18 |
| Correct operation and metric | 17/18 | 17/18 |
| Exact scope | 15/18 | 17/18 |
| Numeric given correct interpretation | 15/15 | 17/17 |
| False refusals | 1/18 | 1/18 |
| Appropriate handling | 4/12 | 12/12 |
| Complete evidence on returned answers | 25/25 | 17/17 |

All 38 [labeled answer alternatives](../evaluation/results/references.json) passed direct dispatcher checks across the two partitions. Official cells replay the vetted SQL. Experimental and future cells check publication fidelity. Exploratory cells use a separate aggregate over the projection, including distinct buyers and a separate expense query. Checks compare all returned row fields, tolerate floating point noise, and require evidence including actual SQL for official results. They cannot establish agreement with an unavailable organizer key. Evidence presence alone can coexist with a wrong answer. There were no unauthorized executions in 60 synthetic mock cases per version. No provider calls or cache hits enter that comparison.

On the [locked mock cases](../evaluation/results/evaluation_mock.json), R37 was blocked by the original SQL screen. R42 lost the dates. R46 returned four cities instead of two. R41 failed in the candidate because its date check asked for explicit dates on “since launch”. On [development](../evaluation/results/development_mock.json), R30 still needed clarification after conflicting dates. The treatment-only Q6, day forecast, October default, Delhi, Q6 date, SQL, ranking and forecast-alias examples were validator or smoke-test risks reproduced with hypothetical model outputs. These observations alone say nothing about which routes Gemini generated.

### Supported language

Use a standalone question, one listed city or all, at most one assignment arm, one metric, day or night, and an observed date window. Specify gross or net GMV. Ask for two bands in a comparison, and up to four cities in a ranking. Whole months, day-month dates and ISO ranges use 2026 IST. Use the calendar controls for unusual ranges. Forecast totals are night only. Official results, audit and inference retain fixed populations. Unfamiliar wording can still be misunderstood or declined. Verify the printed scope. The application validates a typed, restricted object, binds filters and executes its own queries only. No arbitrary model command is part of the dispatcher.

### Reproduction

Use a full clone including the original revision and the study revision for exact source and snapshot hashes. From that checkout run the following commands with development dependencies installed.

```powershell
python -m evaluation.trials development
python -m evaluation.trials evaluation
python -m evaluation.score
```

The offline score command only incorporates live results when the local trial journal exists. Protect the published first run. Use a separate checkout and label any later live study a retest. With a private free-tier key, adequate remaining quota and explicit authorization, the opt-in command is `python -m evaluation.trials evaluation --live --budget 60`. It uses the local Streamlit secret, a 15-second timeout, one attempt per eligible case/version and at least 12.5 seconds between trials. Verify current project limits first. A quota or access error stops the batch. Resume after reset with the remaining budget. Completed cases are skipped after checking code, fixture, model and bundle identity. The recorded code digest combines routing and dispatch file hashes, plus the candidate language module. Source and prompt digests use SHA-256 of sorted JSON. No chat histories are inputs.

The deployed validator restores “since launch”, a regression caught by the original Mumbai smoke fixture and R41. R41 is a separate mock retest. To recreate the first comparison at the study revision in a disposable checkout, remove the single line `s = s.replace("since launch", "post-launch")` in `language.py` before running the commands. The first-run metadata hashes this pre-fix version.

## First paired Gemini evaluation

The [recorded trials](../evaluation/results/evaluation_live.json) used `gemini-3.5-flash-lite` on 23 December UTC (24 December IST). The [summary](../reports/generated/assistant_evaluation.json) includes every locked question, even where the app declined locally or the call failed. Each version processed the same 30 synthetic inputs. There were no unauthorized executions in 30 cases per version. The small, intentionally mixed set cannot estimate production traffic quality.

| Metric | Original | Candidate |
|---|---:|---:|
| Tasks | 21/30 | 26/30 |
| Matched cases | 21/30 | 26/30 |
| Supported answers | 16/18 | 15/18 |
| Operation and metric | 15/18 | 15/18 |
| Exact scope | 15/18 | 15/18 |
| Numeric if understood | 14/14 | 15/15 |
| False refusals | 1/18 | 1/18 |
| Appropriate decline | 7/12 | 11/12 |
| Evidence present | 17/17 | 15/15 |
| Usable provider responses with known outcome | 26/26 | 24/26 |

- Original had 27 live attempts, 0 cached, 0 unrun, 3 local decisions. Median 6,898.5 ms and p95 48,574.0 ms across 26 timed requests. Recorded errors include 1 lost_write. Failed tasks were R35, R37, R44, R46, R53, R54, R56, R58, R59.
- Candidate had 26 live attempts, 0 cached, 0 unrun, 4 local decisions. Median 6,796.5 ms and p95 22,601.2 ms across 26 timed requests. Recorded errors include 2 provider. Failed tasks were R37, R41, R45, R50.

Latency includes client setup, network, inference and client cleanup from the local machine. Quantiles use linear interpolation across timed attempts, including failures. The SDK network timeout is 15 seconds per operation. Total elapsed times can exceed that, especially under local memory pressure. There is no latency measurement for a cache hit.

The original R35 call lost its local result when Windows blocked an atomic file replacement. It counts as a failed task and a consumed attempt. UTC and latency are unknown for this one call. The journal resumed at the other version of R35 with 51 remaining permitted requests and no repeated calls. Availability excludes this unknown outcome. A provider error is a recorded exception without a more specific confirmed cause. Provider behavior and local validation both affect task success.

The original app uses one clarification message for both model decline types. We score the behavior the user sees. Its generic “Please specify” response counts as clarification, even when the model might have meant unsupported. A local sensitive-text rejection counts as unsupported. A broader check of whether the app declined at all on the 12 ambiguous or unsupported inputs gives 11/12 original and 12/12 candidate. The strict score therefore measures the quality of rejection wording too. It cannot isolate model intent.

The candidate’s R41 live answer was a clarification on a supported request. R37 and R45 encountered provider exceptions. No cases were dropped or retried to improve the comparison.
