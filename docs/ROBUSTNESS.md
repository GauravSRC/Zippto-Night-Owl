# Baseline adjustment and targeting

This exploratory follow-up leaves Q12, the four primary hypotheses and the original randomization contrast intact. Include all 42,000 assigned users, including 4,420 with no post-launch delivered purchases. Counts and INR cover eight post-launch weeks. Variable contribution excludes shared fixed costs. The offer changed the night fee. Both arms could order at night.

### Diagnostic and adjustment

The prelaunch day-order count (3 August through 27 September, before treatment) has Pearson correlations of 0.5701 with total post-launch variable contribution, 0.0082 with night orders and 0.0081 with night variable contribution. This is an exploratory choice after seeing outcomes. Evaluate total variable INR and use night counts as a secondary diagnostic, regardless of the resulting significance.

Regress each user outcome on an intercept, assignment to free delivery, prelaunch orders and three city indicators, plus assignment interactions with each of the four covariates. Subtract the full sample mean of each covariate first. Thus the treatment coefficient averages the fitted arm contrast over the same baseline distribution for all assigned users. Use statsmodels OLS with HC3 sandwich standard errors and marginal normal 95% intervals. The raw comparison uses unequal-variance user means. A synthetic randomized test checks the known average effect and independently constructs the HC3 sandwich.

| Outcome per assigned user | Raw effect [95% CI] | Raw SE | Adjusted effect [95% CI] | HC3 SE | SE change |
|---|---|---:|---|---:|---:|
| Total variable INR | −7.75 [−13.93, −1.57] | 3.154 | −7.37 [−12.45, −2.29] | 2.591 | −17.83% |
| Night orders | 0.09658 [0.06696, 0.12619] | 0.01511 | 0.09651 [0.06689, 0.12614] | 0.01512 | +0.03% |

The SE reduction field is 100 × (1 − adjusted SE / raw SE). Baseline adjustment improved precision for total INR only. Shared stores, delivery capacity and interference can alter outcomes under larger deployments. Robust user-level uncertainty does not fix these limitations.

### Segments and decision

Use two separate baseline partitions. Compare the four cities and, separately, prelaunch activity of 0, 1–3 and 4+ orders. These cutoffs describe observed baseline activity and were fixed before segmentation. The [segment rows](../reports/generated/segments.csv) include arm counts, all-hours nonbuyers, zero-night users and unadjusted differences with marginal 95% intervals. Flag fewer than 500 users in either arm for caution. All arms here exceed that descriptive threshold. Wide intervals still signal uncertainty. Never sum across partitions or outcomes.

Within each partition fit a separate saturated regression of each outcome on group indicators, treatment and all treatment-by-group interactions. Test all interaction coefficients jointly with an HC3 Wald chi-square. Correct the four exploratory tests together by Holm, separately from the original primary family. The [smallest corrected p-value](../reports/generated/robustness.json) is 0.151. The positive total point estimates for Bengaluru and 4+ orders each have intervals spanning losses. Even a significant within-segment estimate would not establish a differential effect. There is no convincing profitable subgroup or validated targeting policy.

### Next test

Randomize a capped partial discount against the paid option, stratifying on city and baseline demand. Hold footprint constant, count nonbuyers and follow all assigned users for eight weeks. Pre-register power, tolerances and stopping rules before launch. Require a positive lower 95% bound for incremental total variable contribution per assigned user after incremental operating costs, acceptable full-cash sensitivity, and predeclared noninferiority for on-time service and refunds. Track cancellations and spillovers. If shared capacity binds, design and power a separate store-cluster trial. For changes in hours, measure avoidable staffing costs and displaced demand directly. Nothing here identifies lifetime value or persistent habit.
