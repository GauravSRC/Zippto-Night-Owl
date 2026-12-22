# Analysis contract

The observation calendar runs Monday 3 August to Sunday 22 November 2026. Weeks start on Monday. Launch is inclusive at midnight on 28 September in Asia/Kolkata. Local hours 0 through 3 are Night. At 04:00 Day begins. Convert Z-stamped legacy UTC events once and localize naive app time as IST.

- Q10 and Q11 inspect all raw event rows. Report identical extra records separately from repeated order IDs. Verify that canonical business fields agree before removing duplicates.
- Q1 counts unique delivered non-test purchases over 16 weeks. Use original purchase cohorts since launch for the other operating questions. Link negative REFUNDED events by terminal -R. Later refunds change the purchase's economics and never extend operating coverage.
- Q2 ranks gross purchase GMV less linked refund magnitude by city. Q3 divides night purchases by all purchases. Q4 divides gross GMV by purchases. Q5 divides deliveries within or equal to promise by purchases.
- Q6 divides aggregate contribution by purchases. Q7 seeks the lowest night value by city. Charge hourly rider and packaging once per purchase and fixed cost once per enabled store per post-launch date, including empty nights. Day carries no fixed night cost.
- Q8 divides customers with at least two distinct night purchases by customers with any. Q9 divides linked refund magnitude by gross GMV.
- Q12 divides night purchases by all assigned users in each arm, including inactive users. Relative lift is 100 times (treatment mean / control mean minus one). This descriptive estimate alone establishes neither experimental validity nor significance.

Use pooled numerators and denominators. Zero denominators give unavailable ratios. Report shares as percentages. Retain fixed-precision INR components until presentation.
