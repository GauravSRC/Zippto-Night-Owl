# Free night delivery experiment

This is the current analysis plan. The Phase 1 point estimates were already known when it was written. It is not a preregistration.

## Population and intervention

Both arms can order at night. Assignment changes the night delivery fee. This comparison cannot identify the effect of opening stores at night. Use intent to treat with every assigned customer once, including customers with no eligible purchases. The outcome period is 28 September to 22 November 2026 IST. Link refunds by original purchase. Require unique matching customer and assignment keys, two specified labels and the common launch date. Inspect the fee distribution by arm and band. Flag nonzero treatment fees or nonpositive control fees at night. Do not drop noncompliant users.

Test the 50:50 allocation with a Pearson chi-square statistic (one degree of freedom). Flag p below 0.01 for investigation. Report absolute standardized mean differences of 0.10 or more as balance warnings. For each covariate use the signed free-delivery minus control mean divided by the square root of the average of the two sample variances. Use one indicator per city, signup age in days at launch, prelaunch day purchase count, gross GMV and any purchase over 3 August through 27 September. Passing these diagnostics cannot prove correct randomization.

## Estimation

Primary outcomes are night purchases and night variable contribution in INR per assigned user. Secondary outcomes are night conversion (percentage points) and gross night AOV (INR/order). AOV divides total gross GMV by order count. Nonbuyers contribute zero to both sums. AOV can change with purchaser composition. Report full-cash sensitivity separately. Shared store costs stay in the operating accounts and do not measure experimental cost.

All tests are two-sided. With over 20,000 independent assignment units per arm, use the large-sample normal approximation with unequal-variance standard error sqrt(s²T/nT + s²C/nC) for means. For conversion use an unpooled interval and pooled null two-proportion z test. For AOV use the same independent-arm calculation on customer influence values (GMV minus arm AOV times purchases) divided by mean purchases. Report marginal 95% intervals. Apply Holm step-down adjustment across the four specified outcomes, controlling family-wise error at 5%. Treat other analyses as exploratory.

For relative effects on nonmonetary frequency, conversion and AOV, draw 2,000 bootstrap samples per arm with replacement, seed 20261223, 16 draws per batch. Reuse each sampled customer's paired totals. Report percentile intervals on 100 × (treatment/control − 1). Omit undefined draws and disclose valid counts. If the observed denominator is zero, return unavailable. Use INR differences for contribution. P-values come from null-based analytical tests. Customer independence may be imperfect when stores or riders are shared.
