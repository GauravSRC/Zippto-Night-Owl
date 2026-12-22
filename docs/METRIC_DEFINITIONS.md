# Analysis contract

The observation calendar runs Monday 3 August to Sunday 22 November 2026. Weeks start on Monday. Launch is inclusive at midnight on 28 September in Asia/Kolkata. Local hours 0 through 3 are Night. At 04:00 Day begins. Convert Z-stamped legacy UTC events once and localize naive app time as IST.

- Q10 and Q11 inspect all raw event rows. Report identical extra records separately from repeated order IDs. Verify that canonical business fields agree before removing duplicates.
- Q1 counts unique delivered non-test purchases over 16 weeks. Use original purchase cohorts since launch for the other operating questions. Link negative REFUNDED events by terminal -R. Later refunds change the purchase's economics and never extend operating coverage.
- Q2 ranks gross purchase GMV less linked refund magnitude by city. Q3 divides night purchases by all purchases. Q4 divides gross GMV by purchases. Q5 divides deliveries within or equal to promise by purchases.
- Q6 divides aggregate contribution by purchases. Q7 seeks the lowest night value by city. Charge hourly rider and packaging once per purchase and fixed cost once per enabled store per post-launch date, including empty nights. Day carries no fixed night cost.
- Q8 divides customers with at least two distinct night purchases by customers with any. Q9 divides linked refund magnitude by gross GMV.
- Q12 divides night purchases by all assigned users in each arm, including inactive users. Relative lift is 100 times (treatment mean / control mean minus one). This descriptive estimate alone establishes neither experimental validity nor significance.

Use pooled numerators and denominators. Zero denominators give unavailable ratios. Report shares as percentages. Retain fixed-precision INR components until presentation.

## Event reconciliation

The raw Parquet tables keep original strings and record order. The city dictionary trims and case-folds Bangalore, BLR and Bengaluru to Bengaluru, Bombay and Mumbai to Mumbai, Gurgaon and Gurugram to Gurugram, and Hyd and Hyderabad to Hyderabad. Every event must agree with store and rider geography. Validate customers and assignments one-to-one. The raw test records use C_TEST_QA outside the customer dimension. Record their count and exempt only test rows from customer geography checks.

Compare each ID on instant, canonical city, status, identifiers, monetary fields, promotion, timing and test flag. Choose the first source record only after agreement. See duplicates.parquet for removed rows and survivor references. Conflicts stop the build and write quarantine.parquet. Fix the upstream discrepancy before rebuilding. A run without a manifest is incomplete.

The [waterfall](../reports/generated/waterfall.csv) removes repeated records, test events and cancellations in order, then routes refunds to a separate ledger. The [coverage checks](../reports/generated/cleaning.json) count later refunds by event date. The ledger contains both refund time and original placement cohorts. The delivered table joins a single refund total per parent. Each assigned customer has one post-launch outcome and one row per post-launch Monday in user_weeks.parquet, including zero-order periods.
