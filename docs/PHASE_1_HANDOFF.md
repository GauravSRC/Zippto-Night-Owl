# Phase 1 handoff

> Historical milestone record. See the [current release](../README.md), [deployment](DEPLOYMENT.md) and [submission links](SUBMISSION.md) for current instructions.

The public repository contains reproducible source and compact evidence. The dashboard runs locally. It needs the prepared tables. The [ledger](ROADMAP.md) reserves ten planned milestones after this one plus a correction slot. Use the full fifth SHA supplied after the push for [Kaggle](KAGGLE.md).

## What the numbers say

Night orders earned INR 1,345,906.95 before store costs. The enabled calendar cost INR 2,060,800.00. The difference was a loss of INR 714,893.05 over 29,343 purchases. Full-cash refund treatment increases that loss to INR 1,010,511.71. The free-delivery arm placed more night orders per assigned user. The point estimate alone cannot establish whether incremental demand pays for the offer.

| Question | Observed result |
|---|---|
| Q1 · Clean purchases | 316,981 over all 16 weeks |
| Q2 · Net GMV since launch, INR | Bengaluru 32,123,771.74, Mumbai 29,164,027.49, Gurugram 17,017,372.66, Hyderabad 16,815,852.52 |
| Q3 · Night share | 29,343 of 173,726 orders, or 16.89% |
| Q4 · Gross AOV | Night INR 475.08 and day INR 575.30 |
| Q5 · Within promise | Night 80.31% and day 66.58% |
| Q6 · Contribution per purchase | Night −INR 24.36 and day INR 94.88 |
| Q7 · Lowest night contribution per purchase | Hyderabad at −INR 54.67 |
| Q8 · Repeat night buyers | 7,687 of 8,968, or 85.72% |
| Q9 · Refunded share of gross GMV | Night 2.72% and day 1.81% |
| Q10 · Duplicate business rows removed | 3,702 before eligibility exclusions |
| Q11 · Raw UTC records | 102,224 before any removal |
| Q12 · Night orders per assigned user | Free delivery 15,754 / 21,098 = 0.746706 and control 13,589 / 20,902 = 0.650129. Relative lift 14.85% |

Use the [executed SQL and denominators](../reports/generated/answers.md) for exact populations and the [financial bridge](../reports/generated/bridge.md) for the alternative refund convention. The official operating windows always follow original placement.

## Walkthrough

1. Start with the [manifest](../reports/generated/manifest.json). The CLI and notebook share `pipeline.run`. It reads the supplied files as strings, records stable source references, writes typed Parquet, and publishes a manifest after the input hashes are rechecked. Rerunning rebuilds the local tables. A failed run leaves no valid completion marker.
2. [Audit](../reports/generated/audit.md) counts overlap. Of 340,249 events, 1,133 extras were exact repeats. The remaining 2,569 extra records required comparing normalized cities and instants. Convert legacy Z timestamps once and localize app timestamps to IST. Compare status, dimensions, financial and delivery fields before retaining the earliest source record. Inspect the local duplicates ledger for provenance.
3. The [waterfall](../reports/generated/waterfall.csv) starts from 336,547 distinct events after deduplication. Route 900 test records and 8,661 cancellations out of eligibility. Link 10,005 refunds by terminal -R to delivered parents, aggregate first, and preserve the event time. All 36 later refunds belong to earlier purchases. The 56 operating dates stop on 22 November.
4. Rebuild prices from the supplied JSON and hourly CSV. The [accounting note](METRIC_DEFINITIONS.md) explains goods recovery and detail allocations. The calendar contains 16 enabled stores × 56 dates. Each of these 896 nights had orders in this version. Empty-night retention is tested separately. Day has no assumed store overhead.
5. The local dashboard opens ephemeral DuckDB views over Parquet. Its queries pool the selected city and band before division. Cache keys use manifest identity. The official question registry remains separate. Verify saved answers re-executes the 12 packaged SQL files. The notebook exports a limited ZIP with review data and interactive charts.
6. All observed dataset checkpoints matched. Local verification included synthetic edge cases, independent Decimal checks, real SQL replay, Streamlit AppTest, Chrome desktop and narrow layouts, downloads, wheel installation and an executed notebook. No unresolved duplicate or refund conflicts were found. The browser checks are spot checks. The Kaggle UI and public deployment are unverified.

## Next milestone

Begin with assignments and `user_outcomes.parquet`. There are 42,000 assigned users, including 4,420 with no post-launch purchases. Confirm assignment integrity, assess balance using pre-launch activity, specify user-level inference and uncertainty, and examine the economics of fee waivers before interpreting growth. The zero-filled user-week panel is available for later novelty and daytime-spillover work.

Full interaction design, hosting of prepared artifacts, forecasting, Gemini, break-even scenarios, report, CFO memo, final AI evidence and submission checks remain open. Optional dark-mode wipe, number odometer, pill glide, toggle and origin-aware menu refinements must preserve immediate legibility, keyboard focus, touch targets and reduced motion. Avoid decorative transitions on financial figures.
