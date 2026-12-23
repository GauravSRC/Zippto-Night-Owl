# Release 21 walkthrough

The brief gives the walkthrough half the weight. Open the public dashboard and the memo before recording. Keep private settings and visitor questions off camera.

| Minutes | Demonstration | Point to make |
|---|---|---|
| 0–2 | Report & decision, then Night in Overview | The fee offer and store economics are separate decisions. |
| 2–5 | Data Quality, Q6 and the SQL replay | Trace UTC conversion, duplicates, refund parents and the zero-order calendar. Explain recovery uncertainty. |
| 5–9 | Experiment and baseline groups | Include nonbuyers. Explain the frequency gain, negative variable effect, adjustment and four corrected tests. |
| 9–12 | Forecast checks | Compare five methods, then switch to combined totals. Show the single 28-day origin and imperfect coverage. |
| 12–15 | Four-week contribution | Trace 448 store-nights and both refund assumptions. Explain city gaps and why path totals precede quantiles. |
| 15–18 | Ask the data | Run Q6 locally and open evidence. Contrast hypothetical dropped scope with actual Gemini failures. Show the first score and corrected date regression. |
| 18–20 | CFO memo | Test capped discounts with a contribution hurdle and service guardrails. Separate avoidable store cost tests. |

## Detailed original demo notes

# Zippto Night Owl · 20-minute walkthrough

Keep the [dashboard](https://zippto-night-owl-india-ai.streamlit.app/), [memo](../reports/Zippto_Night_Owl_CFO_Memo.pdf) and [executed answers](../reports/generated/answers.md) open. Source paths below start at [src/zippto_night_owl](../src/zippto_night_owl).

## 00–02 · What decision can we defend?

The waiver raised orders per assigned user by 14.85% and reduced night variable contribution by ₹12.73 per user. Do not expand blanket free delivery. Test narrower eligibility against paid terms, with total contribution as the primary decision metric and on-time performance as a guardrail. Both groups had night access. Testing store hours needs a separate design with avoidable costs and displaced demand.

**Would you close the stores?** The measured loss justifies a footprint review. It cannot show how many orders would move to daytime or which expenses could actually be avoided.

## 02–06 · Show a record crossing midnight

Open `audit.py::inspect_orders`, `clean.py::clean` and `sql/models/events.sql`. A legacy timestamp of 27 Sep 18:30 UTC becomes 28 Sep 00:00 IST and enters launch-night demand. A local 04:00 placement belongs to Day. Count all 102,224 UTC rows before exclusions. Keep flags separate from the [waterfall](../reports/generated/waterfall.csv).

Trace `purchases.sql` and `cohorts.sql`. Compare canonical business fields, reject conflicts, retain the first source row and preserve survivor references. Deduplicate before excluding tests. Refunds follow the original parent, including 36 later events. A return adjusts revenue without creating another delivery or extending demand.

**Why 917 test rows and 900 exclusions?** Seventeen were duplicates already removed among the 3,702 extra IDs. The 1,133 exact repeats are also a subset of those extras. City corrections can overlap both.

## 06–10 · Reconcile one night of economics

Show `sql/models/economics.sql`, `economics.py::verify` and the [bridge](../reports/generated/bridge.md). Gross GMV less refunds gives net GMV. Subtract discounts, apply the 22% goods margin and add collected fees. Deduct hourly rider cost and ₹7 packaging once per delivery. The full-cash check deducts refunds after applying margin. Goods recovery is unspecified.

Night variable contribution was ₹1,345,906.95. Expense across 896 enabled store-nights was ₹2,060,800. Night operating loss was ₹714,893.05.

**What if no one ordered?** In `tests/test_filters.py::test_blank_night_retains_expense`, store T on 28 September has zero orders but still costs ₹2,300. Contribution is −₹2,300 and contribution per order is undefined. This is a fixture. No actual empty night is needed to test the rule.

**Why do repeat percentages differ?** Overview uses all selected purchases and buyers (84.40% since launch). Q8 counts 7,687 repeat night buyers among 8,968 night buyers (85.72%). Both require at least two purchases within their own scope.

## 10–14 · Defend the inference

Open `sql/models/users.sql`, `inference.py::compare`, `inference.py::resample` and `longitudinal.py::paired`. The randomized unit is a customer. Include 4,420 zero-order customers among 42,000 assigned. Compare 15,754 / 21,098 with 13,589 / 20,902. The 50:50 allocation diagnostic gives p = 0.339. Small standardized differences and fee checks help detect errors without proving perfect assignment.

AOV is a ratio of totals with paired customer GMV and orders. Resample whole customers for relative intervals. Use null-based tests and Holm adjustment across four outcomes. AOV and conversion remain uncertain. Compare within-person weekly rates in weeks 3–8 against 1–2 before contrasting arms. The night effect weakened. Estimated total variable contribution fell ₹7.75 per assigned user, an exploratory result.

**Why exclude shared fixed costs from the experiment?** One user's offer does not independently open a store. Allocating cost across arms reconciles the accounts, but it does not measure incremental expense caused by that user. A policy applied to every customer may change capacity and demand.

## 14–17 · Show the dashboard

Choose Night → Mumbai → SMUM00 → a week → control. Open the bounded order details, reset, then replay the fixed answers. In Scenarios compare 32.75 observed orders per enabled store-night to 50.14 required. Increase collected fee by ₹1 with demand fixed, then reset. The margin gain equals the order count in INR. No elasticity estimate is implied.

In Ask the data run the Mumbai local example. Expand Evidence and parameters. Show `routing.py::validate` and `assistant.py::dispatch`. If a key is configured, ask the same question naturally. The model selects an operation. The app validates its arguments and computes the answer locally. A disabled button or quota error still leaves verified local queries available.

## 17–20 · Explain forecasting and verification

In `forecast.py::develop` compare two one-week origins on the first 28 days. The recent weekday mean won. Predict the next 28 days once, then refit for 23 Nov – 20 Dec. MAE was 10.65 orders per city-day, WAPE 8.35%. At nominal 95%, 91.07% of held-out city-days fell inside. Two residual weeks cannot establish future coverage. Sum joint paths before quantiles.

**Why no GPU?** Four short city series, SQL aggregation and bounded customer resampling run on CPU. There are only eight operational weeks. Random splits would reveal future information.

Show the [AI log](AI_USAGE.md) and missing spillover.csv. Full local data hid an omitted public file until clean CI failed. The packaged download test now forces the public directory. Finish with `python -m pytest -q -rs`, `python -m publication.check` and the [CPU notebook guide](KAGGLE.md).
