# Free night delivery experiment

This is the current analysis plan. The Phase 1 point estimates were already known when it was written. It is not a preregistration.

## Population and intervention

Both arms can order at night. Assignment changes the night delivery fee. This comparison cannot identify the effect of opening stores at night. Use intent to treat with every assigned customer once, including customers with no eligible purchases. The outcome period is 28 September to 22 November 2026 IST. Link refunds by original purchase. Require unique matching customer and assignment keys, two specified labels and the common launch date. Inspect the fee distribution by arm and band. Flag nonzero treatment fees or nonpositive control fees at night. Do not drop noncompliant users.

Test the 50:50 allocation with a Pearson chi-square statistic (one degree of freedom). Flag p below 0.01 for investigation. Report absolute standardized mean differences of 0.10 or more as balance warnings. For each covariate use the signed free-delivery minus control mean divided by the square root of the average of the two sample variances. Use one indicator per city, signup age in days at launch, prelaunch day purchase count, gross GMV and any purchase over 3 August through 27 September. Passing these diagnostics cannot prove correct randomization.

## Estimation

Primary outcomes are night purchases and night variable contribution in INR per assigned user. Secondary outcomes are night conversion (percentage points) and gross night AOV (INR/order). AOV divides total gross GMV by order count. Nonbuyers contribute zero to both sums. AOV can change with purchaser composition. Report full-cash sensitivity separately. Shared store costs stay in the operating accounts and do not measure experimental cost.

All tests are two-sided. With over 20,000 independent assignment units per arm, use the large-sample normal approximation with unequal-variance standard error sqrt(s²T/nT + s²C/nC) for means. For conversion use an unpooled interval and pooled null two-proportion z test. For AOV use the same independent-arm calculation on customer influence values (GMV minus arm AOV times purchases) divided by mean purchases. Report marginal 95% intervals. Apply Holm step-down adjustment across the four specified outcomes, controlling family-wise error at 5%. Treat other analyses as exploratory.

For relative effects on nonmonetary frequency, conversion and AOV, draw 2,000 bootstrap samples per arm with replacement, seed 20261223, 16 draws per batch. Reuse each sampled customer's paired totals. Report percentile intervals on 100 × (treatment/control − 1). Omit undefined draws and disclose valid counts. If the observed denominator is zero, return unavailable. Use INR differences for contribution. P-values come from null-based analytical tests. Customer independence may be imperfect when stores or riders are shared.

## Persistence and substitution

The panel includes each person in each post-launch week, with zero outcomes when inactive. Reconcile every person's weekly amounts against the full period. Weekly pointwise intervals and the following secondary contrasts are exploratory and outside the four-outcome Holm family.

For each person compute the sum in weeks 3–8 divided by six less the sum in weeks 1–2 divided by two. Compare these paired changes between arms with the same unequal-variance method. This preserves dependence within a customer. A decline in both arms alone cannot establish novelty. See [weekly estimates](../reports/generated/weekly.md) and [paired and daytime comparisons](../reports/generated/spillover.md). Charts are generated under artifacts/charts.

Compare day and total counts and both contribution conventions by assignment over all eight weeks. Separately describe day purchases by observed night buyer status alongside prelaunch activity. That split selects on subsequent purchasing. Only the assignment contrasts address a randomized offer. A half-treated market with common capacity may differ from a universal rollout. Long-run value remains unknown.

## Reading the v1.1 evidence

The offer increased night frequency but reduced night variable contribution. Neither conversion nor AOV shows a clear change after adjustment. Night fee revenue was zero across all treatment purchases versus INR 25 per control purchase. Both arms paid INR 15 during the day. Prelaunch active shares differed by about one percentage point, though standardized differences were small.

The night order effect fell by 0.01756 purchases per user per week between the two windows. This is consistent with a fading effect. Eight weeks cannot establish its mechanism or permanence. The day-order interval spans both small decreases and increases. The observed positive daytime contribution difference does not fully offset lost night contribution. The estimated total difference is −INR 7.75 per assigned customer (95% interval −13.93 to −1.57), an exploratory estimate. Both the primary and full-cash conventions give a negative total contrast.

## Reproducing the comparison

See the [assignment checks](../reports/generated/assignment_checks.json), [balance diagnostics](../reports/generated/balance.csv), [full contrasts](../reports/generated/effects.csv) and [separate association table](../reports/generated/association.csv). The largest absolute standardized difference was 0.031. The 42,000-user analysis includes 4,420 customers without post-launch purchases. The balanced panel contains 336,000 records, including 211,383 zero-order weeks.

The Phase 2 ZIP preserves one row per customer in key order and omits original identifiers. For a standalone replay of the four contrasts, assign sequential row numbers to customer_id without reordering rows. Weekly arm estimates and paired-change statistics are included as reports. Reconstructing the full panel requires the original inputs and the shared pipeline.

## Release 21

See the [extended methods and results](ROBUSTNESS.md) and [evaluation card](EVALUATION.md).
