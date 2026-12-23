"""Generate the decision memo and full evidence report from the public snapshot."""

from decimal import Decimal
from pathlib import Path

import pandas as pd

from zippto_night_owl.answers import display
from zippto_night_owl.bundle import validate
from zippto_night_owl.metrics import overview
from zippto_night_owl.review import read_json, verify_answers
from zippto_night_owl.scenarios import compare, inputs
from zippto_night_owl.storage import checksum, dump, manifest

from .layout import LIGHT, MINT, MUTED, NAVY, RED, TEAL, WHITE, WIDTH, Book, L

DATA = Path("app_data")
REPORTS = DATA / "reports"
DEST = Path("reports")
REPO = "https://github.com/GauravSRC/Zippto-Night-Owl"
LIVE = "https://zippto-night-owl-india-ai.streamlit.app/"


def read(name):
    return read_json(REPORTS / (name + ".json"))


def csv(name):
    return pd.read_csv(REPORTS / (name + ".csv"))


def num(value, digits=2):
    return f"{Decimal(str(value)):,.{digits}f}".replace("-", "−")


def interval(r, d=3):
    return f"[{num(r['low'], d)}, {num(r['high'], d)}]"


def money(v):
    return ("−" if float(v) < 0 else "") + "₹" + num(abs(Decimal(str(v))))


class Report(Book):
    def __init__(self, title):
        super().__init__(checksum(DATA / "bundle.json")[:12], title)
        self.day, self.night = read("bridge")
        self.b, self.sim, self.detail = compare(inputs(DATA))
        self.effects = read("effects")
        self.q = read("answers")
        self.spill = read("spillover")
        self.novel = read("novelty")
        self.audit = read("audit")
        self.clean = read("cleaning")

    def memo(self):
        self.page(
            "CFO memo  /  M6",
            "Do not expand free night delivery",
            "Decision for Finance and Operations   /   28 September – 22 November 2026   /   Four cities",
        )
        n, b = self.night, self.b
        outlook = read("outlook")
        freq, margin = self.effects[:2]
        total = self.spill[3]
        top = self.y - 6
        self.box(L, top, WIDTH, 87, NAVY, 8)
        self.text(L + 15, top + 24, "DECISION", 10, "B", "#6DE3CB")
        self.y = top + 47
        self.paragraph(
            "Keep the paid option as the reference. Test a narrower offer before committing more budget. Evaluate whether to operate at night separately.",
            13.3,
            WIDTH - 34,
            L + 15,
            WHITE,
            "B",
        )
        self.y = top + 119
        evidence = [
            (
                "More orders came at a cost",
                f"Free delivery raised night orders per assigned user by {freq['lift_pct']:.2f}% (95% interval {freq['lift_low']:.2f}% to {freq['lift_high']:.2f}%). Night variable contribution fell by {money(-margin['difference'])} per assigned user (95% interval {money(margin['low'])} to {money(margin['high'])}).",
            ),
            (
                "Daytime purchases did not close the estimated gap",
                f"The estimated eight-week change in total variable contribution was {money(total['difference'])} per user (95% interval {money(total['low'])} to {money(total['high'])}). Daytime contribution alone remains uncertain. These follow-up comparisons are exploratory.",
            ),
            (
                "Night operations also need a separate cost test",
                f"Night operations lost {money(-b['per_order'])} per order. At {num(outlook['primary']['orders'], 0)} deliveries over 23 Nov – 20 Dec, unchanged city margins and {outlook['store_nights']} store-nights imply a {money(-outlook['primary']['contribution'])} loss, or {money(-outlook['cash']['contribution'])} with full refunds.",
            ),
        ]
        for i, (title, body) in enumerate(evidence, 1):
            self.box(L, self.y - 15, 28, 28, MINT, 7)
            self.text(L + 10, self.y + 4, str(i), 12, "H", TEAL)
            self.text(L + 41, self.y, title, 13.2, "B", NAVY)
            self.y += 21
            self.paragraph(body, 11.4, WIDTH - 44, L + 41, gap=21)
        self.heading("Risks to the decision")
        self.paragraph(
            f"Both groups could order at night. Shared riders and stores could behave differently at full scale. The cost sheet leaves refund recovery open. Deducting full cash refunds increases the night loss to {money(-Decimal(n['sensitivity_contribution']))}."
        )
        self.heading("Next decision gate")
        self.paragraph(
            "Randomize a capped, targeted fee offer against current paid terms. Require the lower confidence bound on incremental total variable contribution per assigned user to exceed zero, with on-time performance protected. Separately test matched store-night schedules using avoidable costs, displaced orders and service access.",
            11.2,
        )
        self.text(
            L,
            769,
            "Basis   /   Intent to treat for the offer. Full calendar costs for operations. All amounts in INR.",
            9.3,
            "B",
            TEAL,
        )

    def scope(self):
        c = self.clean
        self.page(
            "Data  /  M1",
            "Follow purchases through the ledger",
            "Zippto Night Owl v1.1   /   Original placements from 3 August through 22 November 2026",
        )
        self.heading("Source files and grain")
        self.table(
            ["Input", "Rows", "Unit"],
            [
                (name, f"{item['rows']:,}", unit)
                for (name, item), unit in zip(
                    self.audit["tables"].items(),
                    [
                        "Event, including later refund events",
                        "Customer",
                        "Store",
                        "Rider",
                        "Customer allocation",
                        "Local placement hour",
                    ],
                    strict=True,
                )
            ],
            [32, 16, 52],
            left=(0, 2),
        )
        self.paragraph(
            "The accompanying cost sheet sets expense assumptions. The README and questions file complete the nine original inputs. The analysis manifest retains the input SHA-256 digests. Raw text and one-based source record numbers remain in the private build."
        )
        self.heading("Classify the original placement once")
        self.paragraph(
            "Convert timestamps ending in Z to Asia/Kolkata. Read naive app timestamps as local. For example, 27 Sep 18:30 UTC becomes 28 Sep 00:00 IST, the inclusive launch instant. Night covers midnight up to, but excluding, 04:00. Weeks start Monday. The first eight weeks establish the prelaunch baseline."
        )
        self.heading("Disjoint cleaning waterfall")
        self.table(
            ["Stage", "Routed out", "Remaining"],
            [
                (r.stage, f"{r.removed:,}", f"{r.remaining:,}")
                for r in csv("waterfall").itertuples()
            ],
            [58, 21, 21],
        )
        self.paragraph(
            f"The negative refund ledger links {c['refunds']:,} events to original purchases by parent ID. The {c['post_window_refunds']} events after the cutoff adjust earlier cohorts. No extra demand day is added. Purchases count once even after full refund."
        )
        self.paragraph(
            f"Final grains include delivered parent, enabled store-date, assigned customer and assigned customer-week. The panel contains {c['user_weeks']:,} records including zero weeks.",
            10.4,
            color=MUTED,
        )

    def quality(self):
        a = self.audit
        self.page(
            "Data  /  M1",
            "Which records changed, and why?",
            "Raw flags can overlap. Only the previous waterfall subtracts rows in sequence.",
        )
        issues = a["issues"]
        actions = {
            "raw_rows": "Retain immutable input text and lineage.",
            "utc_stamped": "Convert Z timestamps before banding.",
            "exact_extras": "Collapse identical repeats within ID extras.",
            "order_id_extras": "Check canonical fields, then keep first record.",
            "variant_extras": "Normalize city and instant. Reject conflicts.",
            "source_time_mismatch": "Stop on source and timezone disagreement.",
            "missing_order_id": "Require a valid business key.",
            "invalid_test_flag": "Require an explicit test flag.",
            "test_rows": "Exclude test survivors after deduplication.",
            "unknown_status": "Require a recognized event status.",
            "refund_id_status_mismatch": "Check terminal -R against refund status.",
            "unexpected_gmv_sign": "Require positive purchase and negative refund.",
            "no_promo": "Blank code means no promotion. Retain.",
            "missing_duration_structural": "Expected for cancellations and refunds.",
            "missing_duration_delivered": "Require delivery duration for service metrics.",
            "gmv_above_3000_review": "Review absolute INR amount. Keep valid rows.",
            "duration_above_25_review": "Review long trips without trimming.",
        }
        self.table(
            ["Raw diagnostic", "Rows", "Treatment"],
            [(k.replace("_", " "), f"{v:,}", actions[k]) for k, v in issues.items()],
            [36, 12, 52],
            size=9.4,
            h=18,
            left=(0, 2),
        )
        raw = self.clean["test_rows_without_customer"]
        survivors = int(csv("waterfall").iloc[2].removed)
        self.paragraph(
            f"All {raw:,} unmatched customer references belonged to test events. Deduplication removed {raw - survivors} repeats before excluding {survivors} test events. Validate dimensions and geography on eligible rows. Conflicting IDs stop the build for review.",
            10.3,
        )
        self.heading(f"City corrections affected {a['city_corrections']:,} raw rows")
        rows = []
        for city, count in self.clean["delivered_by_city"].items():
            changes = [r for r in a["city_mapping"] if r["city"] == city and r["corrected_rows"]]
            rows.append(
                [
                    city,
                    ", ".join(r["raw_city"].replace(" ", "·") for r in changes),
                    num(sum(r["corrected_rows"] for r in changes), 0),
                    f"{count:,}",
                ]
            )
        self.table(
            ["Canonical city", "Corrected variants", "Raw edits", "Delivered"],
            rows,
            [20, 42, 18, 20],
            size=9.5,
            h=21,
            left=(0, 1),
        )
        self.paragraph(
            "A dot marks a trailing space. Trim trailing spaces and normalize case and aliases before matching geography. City edits remove no purchases. The detailed city_mapping.csv keeps the original text and counts.",
            10,
            color=MUTED,
        )

    def finance(self):
        d, n = self.day, self.night
        self.page(
            "Economics  /  M2",
            "Where the night margin goes",
            "Both arms combined   /   28 Sep – 22 Nov 2026   /   INR   /   Deductions shown as positive amounts",
        )
        labels = [
            ("Delivered orders", "orders"),
            ("Gross purchase GMV", "gross_gmv"),
            ("Linked refund value", "refunded_gmv"),
            ("Net GMV", "net_gmv"),
            ("Discounts", "discounts"),
            ("Delivery fees collected", "fees"),
            ("Net company revenue", "net_revenue"),
            ("Rider expense", "rider_cost"),
            ("Packaging", "packaging_cost"),
            ("Variable contribution", "variable_contribution"),
            ("Enabled night store expense", "fixed_cost"),
            ("Operating contribution", "contribution"),
            ("Full-cash operating contribution", "sensitivity_contribution"),
        ]
        rows = [
            [label, *[num(r[k], 0 if k == "orders" else 2) for r in (d, n)]] for label, k in labels
        ]
        rows.append(
            [
                "Primary contribution / order",
                *[num(a["contribution_per_order"]) for a in self.q[5]["results"]],
            ]
        )
        self.table(["Component", "Day", "Night"], rows, [46, 27, 27], h=22)
        self.heading("Refund recovery changes the loss")
        costs = self.audit["costs"]
        self.paragraph(
            f"Primary net revenue equals {float(costs['gross_margin_on_goods']):.0%} of gross GMV less both discounts and linked refunds, plus collected delivery fees. This assumes proportional recovery of goods costs. Full cash first applies goods margin to gross GMV less discounts, adds fees and deducts the entire refund. The source does not specify recovery."
        )
        self.heading("Charge each expense at its own grain")
        self.paragraph(
            f"Apply the local-hour rider rate and {money(costs['packaging_cost_per_order'])} packaging once per delivered parent. Charge {money(self.b['fixed_per_night'])} for each of {n['store_nights']:,} enabled store-nights, even when empty. Fixed expense belongs to the service. Allocating it to an arm cannot identify the cost caused by an offer."
        )
        self.paragraph(
            "Gross AOV divides purchase GMV by purchases. The refund rate divides linked refund value by gross GMV. Daytime receives no night fixed charge.",
            10,
            color=MUTED,
        )

    def cities(self):
        self.page(
            "Economics  /  M2",
            "Every city lost money at night",
            "Operating contribution per delivered order   /   Both arms   /   After enabled store costs",
        )
        bands = {band: overview(DATA, band=band)[1]["city"] for band in ("Night", "Day")}
        self.heading("Night losses per order   /   INR")
        frame = bands["Night"].sort_values("contribution_per_order")
        for r in frame.itertuples():
            self.text(L, self.y + 10, r.city, 11, "B")
            self.box(L + 96, self.y - 2, 338, 14, LIGHT, 3)
            self.box(L + 96, self.y - 2, 338 * abs(r.contribution_per_order) / 60, 14, RED, 3)
            self.text(L + WIDTH, self.y + 10, money(r.contribution_per_order), 11, "B", RED, True)
            self.y += 32
        self.paragraph(
            "Bar length represents the magnitude of the loss on a common scale from zero to ₹60 per order. Pooled margins weight actual orders. Cities with lower demand spread store expense over fewer purchases.",
            10,
            color=MUTED,
        )
        for band, rows in bands.items():
            self.heading(band + "   /   Since launch")
            self.table(
                ["City", "Orders", "Net GMV", "Contribution", "INR/order", "On time"],
                [
                    [
                        r.city,
                        num(r.orders, 0),
                        num(r.net_gmv),
                        num(r.contribution),
                        num(r.contribution_per_order),
                        num(r.on_time_pct) + "%",
                    ]
                    for r in rows.itertuples()
                ],
                [18, 12, 22, 21, 14, 13],
                size=9.4,
            )
        low = self.q[6]["results"][0]
        self.paragraph(
            f"{low['city']} has the lowest night contribution per order. Daytime surplus can conceal a night loss in an all-hours view. Check store-level economics before testing any change to coverage."
        )

    def experiment(self):
        a = read("assignment_checks")
        self.page(
            "Experiment  /  M4",
            "What did free delivery change?",
            "Intent to treat   /   All assigned customers   /   Night access available in both arms",
        )
        self.paragraph(
            f"Assignment on {a['assigned_at']} covered {a['assigned']:,} unique customers, including {self.clean['inactive_assigned_users']:,} without post-launch orders. Free delivery had {a['observed']['free_delivery']:,} users and control had {a['observed']['control']:,}. The 50:50 Pearson test against {a['expected_each']:,.0f} each gave p = {a['srm_p']:.4f} (flag below {a['srm_threshold']}). Night fee exceptions numbered {a['night_fee_exceptions']}."
        )
        fees = {
            (r["band"], r["experiment_group"]): r["delivery_fee"] for r in a["fee_distribution"]
        }
        self.paragraph(
            f"Night fee per purchase was {money(fees['Night', 'free_delivery'])} versus {money(fees['Night', 'control'])}. Both groups paid {money(fees['Day', 'control'])} by day. This comparison estimates the fee offer. Opening hours were common to both groups.",
            10.6,
        )
        self.heading("Pre-launch balance   /   3 Aug – 27 Sep")
        self.table(
            ["Covariate", "Free delivery", "Control", "Std. difference"],
            [
                [
                    r.covariate.replace("_", " "),
                    num(r.free_delivery, 4),
                    num(r.control, 4),
                    num(r.smd, 4),
                ]
                for r in csv("balance").itertuples()
            ],
            [33, 22, 22, 23],
            h=18.5,
            size=9.4,
        )
        self.paragraph(
            "Age is days since signup. Activity and city entries are proportions. Standardized differences use the root mean of the two arm variances. None reached an absolute 0.10. These diagnostics cannot establish perfect randomization.",
            10.1,
        )
        self.heading("Free delivery minus control   /   95% marginal intervals")
        names = [
            "Orders / user",
            "Variable ₹ / user",
            "Conversion, pp",
            "Gross AOV, ₹",
            "Full cash ₹ / user",
        ]
        table = []
        for name, r in zip(names, self.effects, strict=True):
            factor = 100 if r["metric"] == "converted" else 1
            table.append(
                [
                    name,
                    num(r["free_delivery_estimate"] * factor, 3),
                    num(r["control_estimate"] * factor, 3),
                    num(r["difference"], 3),
                    interval(r, 3),
                    f"{r['p']:.2g}",
                    f"{r['holm_p']:.2g}" if "holm_p" in r else "Expl.",
                ]
            )
        self.table(
            ["Metric", "Free", "Control", "Change", "95% interval", "Raw p", "Holm p"],
            table,
            [19, 11, 11, 11, 26, 11, 11],
            size=9,
            h=20,
        )
        self.paragraph(
            "Frequency and variable contribution are primary. Conversion and gross AOV are secondary. Holm controls family-wise error across four tests at 5%. Arm conversion is in percent, with change in percentage points. Conversion and AOV remain inconclusive. The full-cash row is exploratory.",
            10.3,
        )

    def persistence(self):
        self.page(
            "Experiment  /  M4 + bonus",
            "The frequency gain weakened",
            "Eight complete weeks   /   Free delivery minus control   /   Exploratory follow-up",
        )
        self.heading("Night purchases per assigned user   /   Weekly 95% intervals")
        weekly = csv("weekly")
        series = weekly[weekly.metric == "night_orders"]
        top = self.y
        lo = min(-0.005, min(series.low))
        hi = max(series.high) * 1.05

        def y(value):
            return top + 101 - 101 * (value - lo) / (hi - lo)

        self.box(L, y(0), WIDTH, 1, MUTED)
        for i, r in enumerate(series.itertuples()):
            x = L + 32 + i * 65
            self.box(x - 1, y(r.high), 2, y(r.low) - y(r.high), TEAL)
            self.box(x - 4, y(r.difference) - 4, 8, 8, TEAL, 3)
            self.text(x - 15, y(r.high) - 5, num(r.difference, 5), 9, "B", NAVY)
            self.text(x - 8, top + 123, "W" + str(r.week), 9, "B", MUTED)
        self.y = top + 149
        r = self.novel[0]
        self.paragraph(
            f"The line marks zero. For each user, subtract the weeks 1–2 average from the weeks 3–8 average. Comparing these paired changes across arms gives {num(r['difference'], 5)} orders per user per week, 95% CI {interval(r, 5)}. The smaller effect is consistent with novelty. Eight weeks cannot show permanence.",
            10.7,
        )
        self.heading("Daytime spillover and combined effects")
        self.table(
            ["Per assigned user", "Change", "95% interval", "Raw p"],
            [
                [name, num(r["difference"], 4), interval(r, 4), f"{r['p']:.3g}"]
                for name, r in zip(
                    [
                        "Day orders",
                        "All orders",
                        "Day variable INR",
                        "Total variable INR",
                        "Day full cash INR",
                        "Total full cash INR",
                    ],
                    self.spill,
                    strict=True,
                )
            ],
            [34, 17, 32, 17],
            size=9.6,
            h=19,
        )
        other, buyer = csv("association").sort_values("converted").itertuples()
        self.paragraph(
            f"Night buyers averaged {buyer.pre_day_orders:.3f} daytime orders before launch and {buyer.post_day_orders:.3f} afterward. Others averaged {other.pre_day_orders:.3f} and {other.post_day_orders:.3f}. Buyer status is self-selected. Prior habits can drive this association. The randomized day-order interval includes losses and gains.",
            10.6,
        )
        self.heading("Inference unit and uncertainty")
        f = self.effects[0]
        self.paragraph(
            f"Use unequal-variance large-sample user means, pooled null z test and unpooled interval for conversion, and paired customer GMV and count influence values for ratio-of-sums AOV. Buyer mix can change AOV. The {f['lift_pct']:.2f}% frequency lift has a 95% interval of {f['lift_low']:.2f}% to {f['lift_high']:.2f}% from {read('assignment_checks')['bootstrap_draws']:,} within-arm user resamples. The current plan followed initial point estimates. Follow-ups are unadjusted. Shared capacity can change at full rollout.",
            10.4,
        )

    def forecast(self):
        m = read("forecast")
        hold = m["holdout"]
        self.page(
            "Demand  /  bonus",
            "Four weeks of night demand",
            "Forecast as of 22 November 2026   /   23 November – 20 December   /   Observed fee mix and footprint",
        )
        self.heading("Expected orders and joint prediction ranges")
        self.table(
            ["City", "Expected orders", "80% range", "95% range"],
            [
                [
                    r.city,
                    num(r.expected, 1),
                    f"{r.low80:,} – {r.high80:,}",
                    f"{r.low95:,} – {r.high95:,}",
                ]
                for r in csv("forecast_total").itertuples()
            ],
            [23, 25, 26, 26],
        )
        self.paragraph(
            "Build one row per operating city-date. Keep genuine zeros. Exclude prelaunch closure and refund-event dates. Each point is an expected count, so sums retain fractions. Future sales are unknown."
        )
        self.heading("One common 28-day holdout   /   26 Oct – 22 Nov")
        data = csv("forecast_metrics")
        data = data[(data.stage == "holdout") & (data.scope == "Pooled city-days")]
        self.table(
            ["Model", "MAE per city-day", "WAPE", "Point fit + predict"],
            [
                [
                    r.model.replace("_", " "),
                    num(r.mae, 3),
                    num(r.wape) + "%",
                    num(r.runtime_ms, 3) + " ms",
                ]
                for r in data.itertuples()
            ],
            [29, 24, 18, 29],
        )
        self.paragraph(
            "Use 28 Sep – 25 Oct for development. After 14 and 21 days predict the next seven days per city. The lowest pooled mean absolute error selected the recent weekday mean over repeated last week and a damped weekly trend. Lock selection and simulation before the holdout. Predict all 28 test days from one origin. WAPE divides absolute error by actual orders."
        )
        self.heading("Simulation and observed coverage")
        self.paragraph(
            f"Refit using all {m['training_days']} days, averaging the latest three matching weekdays. For each of {m['draws']:,} paths, resample whole development error weeks across cities with a random sign. Blend with independent count noise at equal variance weights. Round to nonnegative integers and aggregate within each path before taking quantiles."
        )
        self.paragraph(
            f"Coverage across {hold['observations']} held-out city-days was {hold['coverage_80']:.2%} for nominal 80% intervals and {hold['coverage_95']:.2%} for nominal 95% intervals. Only two development error weeks and one correlated holdout inform this check. Holiday effects, price changes and rollout shifts remain untested.",
            11.2,
            font="B",
            color=TEAL,
        )

    def scenarios(self):
        b = self.b
        cash = compare(inputs(DATA), cash=True)[0]
        self.page(
            "Scenarios  /  bonus",
            "What would it take to cover costs?",
            "Conditional arithmetic   /   All enabled stores   /   Both arms   /   28 Sep – 22 Nov 2026",
        )
        self.heading("Coverage at the observed mix")
        labels = [
            ("Enabled store-nights", "store_nights", 0),
            ("Orders per store-night", "orders_per_night", 3),
            ("Variable INR per order", "unit", 4),
            ("Total fixed INR", "fixed", 2),
            ("Total contribution INR", "contribution", 2),
            ("Break-even expected orders", "target", 2),
            ("Whole orders pooled", "threshold", 0),
            ("Required orders per night", "required_rate", 3),
            ("Uniform whole orders per night", "integer_rate", 0),
            ("Required volume change, %", "volume_gap_pct", 2),
        ]
        self.table(
            ["Measure", "Primary", "Full cash"],
            [[label, num(b[k], d), num(cash[k], d)] for label, k, d in labels],
            [46, 27, 27],
            h=20.5,
        )
        self.paragraph(
            f"With {money(b['fixed_per_night'])} per enabled store-night and unchanged per-order economics, the pooled volume gap is {b['volume_gap_pct']:.1f}%. Divide total fixed expense by positive unit margin. For a uniform threshold, divide by enabled store-nights before rounding up. Real stores need different volumes."
        )
        self.heading("Store mix matters   /   Primary accounting")
        self.table(
            ["City", "Orders", "Store-nights", "Current / night", "Required / night"],
            [
                [
                    r["Area"],
                    num(r["Orders"], 0),
                    num(r["Store-nights"], 0),
                    num(r["Scenario orders/night"]),
                    num(r["Required/night"]),
                ]
                for r in self.detail
                if r["Level"] == "City"
            ],
            [22, 16, 19, 20, 23],
            h=21,
        )
        self.paragraph(
            "Demand scales volume at a fixed footprint. Add only the fee increment and subtract the rider cost change once per projected order. Expense remains on empty nights. Positive expense and a nonpositive unit margin have no finite positive break-even. With no observed orders, the margin is unknown."
        )
        self.paragraph(
            "The controls do not estimate elasticity, redistribution or optimal pricing. Use a controlled test before treating any incremental fee as collectible.",
            10.7,
            color=TEAL,
            font="B",
        )

    def horizons(self):
        self.page(
            "Evaluation   /   Demand",
            "Where the forecast holds up",
            "Retrospective CPU comparison   /   56 operating days   /   Errors in delivered orders",
        )
        frame = csv("forecast_comparison")
        city = frame[frame.scope == "Pooled city-days"]
        total = frame[frame.scope == "National daily"]
        self.heading("City-day MAE across complete weekly origins")
        rows = []
        names = ["Seasonal naive", "Weekday mean", "Damped trend", "Ridge", "Poisson"]
        for label, (_key, g) in zip(names, city.groupby("model", sort=False), strict=True):
            last = g.iloc[-1]
            rows.append(
                [label, *[num(v, 3) for v in g.mae], num(last.wape, 3) + "%", num(last.mase, 3)]
            )
        self.table(
            ["Model", "7 days", "14 days", "28 days", "28d WAPE", "28d MASE"],
            rows,
            [1.55, 1, 1, 1, 1.2, 1.2],
            h=20,
        )
        self.paragraph(
            "At least 28 training days. Four, three and one origins respectively give 112, 168 and 112 pooled forecast rows. The two-week targets overlap. Errors are correlated and this month was already inspected. There is no realized score for 23 Nov – 20 Dec."
        )
        self.paragraph(
            "Ridge and Poisson use city, weekday and a trend scaled within each prefix. All methods forecast directly. Seasonal MASE divides by each training series’ average absolute seven-day change. Positive bias means overforecasting."
        )
        self.heading("Four-city daily totals   /   one 28-day origin")
        self.table(
            ["Model", "MAE", "WAPE", "RMSE", "Bias", "MASE"],
            [
                [label, num(r.mae), num(r.wape) + "%", num(r.rmse), num(r.bias), num(r.mase, 3)]
                for label, r in zip(names, total[total.horizon == 28].itertuples(), strict=True)
            ],
            [1.6, 1, 1, 1, 1, 1],
            h=20,
        )
        self.paragraph(
            "Keep the weekday mean for city planning. It leads on pooled city-day MAE at each horizon. Seasonal naive wins on the four-city total at seven and 28 days."
        )
        self.heading("Original city-day intervals   /   unchanged calibration")
        quality = csv("interval_quality")
        self.table(
            ["Nominal", "Covered", "Observed", "Mean width", "Interval score"],
            [
                [
                    f"{r.nominal}%",
                    f"{r.hits}/{r.n}",
                    num(r.coverage) + "%",
                    num(r.width),
                    num(r.interval_score),
                ]
                for r in quality[quality.scope == "Pooled city-days"].itertuples()
            ],
            h=20,
        )
        self.paragraph(
            "Score adds a tail penalty to width for missed observations. Only two development weeks supplied joint errors. Coverage fell below both nominal levels.",
            10,
        )
        self.link("Protocol and full results", REPO + "/blob/main/docs/FORECAST_EXTENSION.md")

    def outlook(self):
        data = read("outlook")
        primary, cash = data["primary"], data["cash"]
        self.page(
            "Decision   /   Finance",
            "What would cover the footprint?",
            "23 November – 20 December   /   Joint simulation   /   INR unless stated",
        )
        self.heading("Fixed costs are due on every enabled night")
        self.paragraph(
            f"{data['stores']} stores × 28 nights = {data['store_nights']} store-nights. Hold the observed assignment mix and each city’s 28 Sep – 22 Nov variable margin per delivery constant. The new calendar costs {money(primary['fixed'])} even with no orders."
        )
        self.table(
            ["City", "Orders", "Unit INR", "Operating", "Required", "Shortfall"],
            [
                [
                    r["city"],
                    num(r["orders"], 1),
                    num(r["unit"]),
                    num(r["contribution"], 0),
                    num(r["threshold"], 0),
                    num(r["gap"], 1),
                ]
                for r in primary["cities"]
            ],
            [1.4, 1, 1, 1.3, 1.1, 1.1],
            h=20,
        )
        self.paragraph(
            "Primary accounting. Required orders round up. Shortfall uses the exact threshold minus expected orders. Requiring each city to cover its costs differs from allowing the historical sales mix to subsidize weaker locations.",
            10.4,
        )
        self.heading("Demand-only ranges   /   city-specific margins")
        self.table(
            ["Refunds", "Variable", "Operating", "2.5%", "97.5%"],
            [
                [name, *[num(d[k], 0) for k in ("variable", "contribution", "low95", "high95")]]
                for name, d in (("Primary", primary), ("Full cash", cash))
            ],
            h=20,
        )
        self.paragraph(
            f"Sum each path across cities and dates before computing quantiles. {primary['break_even_paths']} of {data['draws']:,} simulated paths reached primary break-even under these assumptions. This limited history cannot establish the true probability of a profit."
        )
        self.heading("Hypothetical additional fee per order   /   operating INR")
        self.table(
            ["Volume", "No change", "+10", "+20", "+30"],
            [
                [
                    str(m) + "%",
                    *[
                        num(row["operating"], 0)
                        for row in primary["grid"]
                        if row["volume_pct"] == m
                    ],
                ]
                for m in (80, 100, 120, 160)
            ],
            h=20,
        )
        self.paragraph(
            f"Closing the primary gap at unchanged volume takes an additional {money(primary['fee_gap'])} per delivery. The grid changes volume independently and adds each fee once. It makes no estimate of elasticity. The pooled historical margin implies {num(primary['pooled']['threshold'], 0)} whole orders at break-even."
        )
        self.link("Future store calendar and assumptions", REPO + "/blob/main/docs/OUTLOOK.md")

    def adjustment(self):
        info = read("robustness")
        self.page(
            "Exploratory   /   Offer design",
            "Is there a case for targeting?",
            "All assigned users   /   Free night delivery minus control   /   Eight-week outcomes",
        )
        corr = info["correlations"]
        self.paragraph(
            f"All {info['assigned']:,} users include {info['nonbuyers']:,} post-launch nonbuyers. Prelaunch orders correlate {corr['total_variable_contribution']:.3f} with total variable INR and {corr['night_orders']:.3f} with night orders. Test precision separately for each outcome."
        )
        self.heading("Centered adjustment   /   marginal 95% intervals")
        rows = []
        for label, r in zip(
            ("Total variable INR", "Night orders"), info["adjustments"], strict=True
        ):
            for method in ("raw", "adjusted"):
                v = r[method]
                rows.append(
                    [label, method, num(v["difference"], 4), num(v["se"], 4), interval(v, 4)]
                )
        self.table(
            ["Outcome", "Model", "Effect", "SE", "95% interval"],
            rows,
            [1.5, 1, 0.9, 0.9, 1.9],
            size=9.4,
            left=(0, 1),
            h=20,
        )
        self.paragraph(
            f"Center baseline order counts and city indicators, then interact each with treatment. The treatment coefficient averages the fitted contrast over all assignees. HC3 standard errors fall {info['adjustments'][0]['se_reduction_pct']:.2f}% for total variable INR and barely change for orders. Interference remains possible."
        )
        self.heading("Separate baseline groups   /   marginal 95% intervals")
        groups = csv("segments")
        rows = []
        for name, g in groups.groupby("segment", sort=False):
            r = g.iloc[0]
            rows.append(
                [
                    name,
                    f"{r.free_delivery_n:,}",
                    f"{r.control_n:,}",
                    f"{r.free_delivery_nonbuyers + r.control_nonbuyers:,}",
                    interval(r, 2),
                    interval(g.iloc[1], 3),
                ]
            )
        self.table(
            ["Group", "Offer", "Control", "No orders", "Total INR", "Night orders"],
            rows,
            [1.16, 0.74, 0.82, 0.91, 1.55, 1.54],
            size=8.9,
            h=21,
        )
        self.paragraph(
            f"Separate partitions by city and by prelaunch orders. Each covers everyone. Smallest Holm p = {min(r['holm_p'] for r in info['interactions']):.3f} across four joint interaction tests. No convincing evidence supports targeting a profitable segment."
        )
        self.paragraph(
            "Randomize a capped discount against paid delivery. Require a positive lower bound for incremental total variable INR after added costs, with on-time and refund guardrails. Check full-cash sensitivity before expansion.",
            10.5,
        )
        self.link(
            "Group sizes, nonbuyers, interaction tests and limitations",
            REPO + "/blob/main/docs/ROBUSTNESS.md",
        )

    def routing_card(self):
        data = read("assistant_evaluation")
        self.page(
            "Evaluation   /   Ask the data",
            "Can the assistant answer in scope?",
            "Synthetic questions drafted with AI   /   First comparison   /   No visitor conversations",
        )
        self.heading("Arithmetic and interpretation")
        self.paragraph(
            f"Direct checks passed for {data['analytical'][0]}/{data['analytical'][1]} labeled answer alternatives across both partitions. Thirty development examples informed the routing changes. The first evaluation below uses 30 separate questions. Each task requires the requested scope and result with evidence, or the appropriate clarification or refusal."
        )

        def ratio(x):
            return f"{x[0]}/{x[1]}" if x[1] else "–"

        rows = []
        for name, key in [
            ("Task success", "success"),
            ("Supported coverage", "coverage"),
            ("Intent and metric", "operation"),
            ("Exact scope", "scope"),
            ("Numeric if understood", "numeric"),
            ("False refusals", "false_refusal"),
            ("Appropriate decline", "handling"),
            ("Evidence present", "evidence"),
        ]:
            rows.append(
                [
                    name,
                    *[
                        ratio(data[k][v][key])
                        for k in ("evaluation_mock", "evaluation_live")
                        for v in ("original", "candidate")
                    ],
                ]
            )
        self.table(
            ["Measure", "Mock old", "Mock new", "Live old", "Live new"], rows, [2, 1, 1, 1, 1], h=20
        )
        self.paragraph(
            "Mocks inject hypothetical routes into each validator. A correct calculation can still answer the wrong question. R42 lost a date window in the original mock. The new date check declined R41 on ‘since launch’. The subsequent fix is a separate retest."
        )
        self.heading("Live Gemini   /   gemini-3.5-flash-lite")
        for name, r in data["evaluation_live"].items():
            times = r["latency_ms"]
            self.paragraph(
                f"{name.title()}   /   {r['attempts']} attempts, {r['cached']} cached, {len(r['unrun'])} unrun. Recorded usable responses {ratio(r['availability'])}. Median {times[0]:,.0f} ms, p95 {times[1]:,.0f} ms across {r['latency_n']} timed calls.",
                10.5,
            )
        self.paragraph(
            "Includes local screening. One original call lost its local write and counts as a failed task with unknown timing. Two candidate provider calls failed. Host load affected latency. Free-tier access and synthetic inputs limit generalization. Check the printed scope and inspect the underlying SQL."
        )
        self.link(
            "Methods, case-level outcomes and error categories",
            REPO + "/blob/main/docs/ROUTING_STUDY.md",
        )

    def guide(self):
        self.page(
            "Product  /  M5 + bonus",
            "How to interrogate the results",
            "The dashboard reads a small, validated snapshot. Public requests never fit models or rebuild raw events.",
        )
        self.link(LIVE, LIVE)
        self.heading("Trace an operating result")
        self.paragraph(
            "Start in Overview, choose Night, then city, store, week or inclusive dates and assignment. Inspect delivered orders for up to 100 matching pseudonymous purchases. Download the sample or the full selection summary. Reset restores both arms and all hours since launch."
        )
        overall = overview(DATA)[0]
        repeat = self.q[7]["results"][0]
        self.paragraph(
            f"All-hours repeat is {overall['repeat_pct']:.2f}% among {overall['customers']:,} buyers. Q8 is {repeat['repeat_pct']:.2f}% among {repeat['night_buyers']:,} night buyers. Each requires two purchases in its own selection. On time includes arrival exactly at the promise. Empty selections retain applicable expense and leave per-order rates unavailable."
        )
        self.paragraph(
            "Occupied nights allocate expenses by original purchase shares. Each arm carries half of empty-night expense. This accounting keeps the two arms additive. The experiment instead compares variable outcomes for every assigned customer."
        )
        self.heading("Check a claim against its source")
        self.paragraph(
            "Questions & SQL replays the twelve fixed populations. Data Quality shows spelling changes and exclusions. Experiment retains the complete assigned population. Forecast offers conditional daily and weekly ranges by city. Scenarios lets you change fees, rider expenses, demand and fixed costs separately. Report & decision provides both PDFs."
        )
        self.heading("Ask the data")
        self.paragraph(
            "A submitted public question goes to Gemini for one structured routing decision. The application validates operations and filters, then runs approved local calculations or retrieves a published result. Check the resolved dates, denominator, units and evidence panel. The model receives no order rows. Do not send personal details."
        )
        self.paragraph(
            "On 23 Dec 2026 the local gemini-3.5-flash-lite project returned usable routes for Q6, Mumbai night demand and the four-week forecast. Explicit launch dates and the default period resolved identically. These checks cover examples only. Hosted credentials and quotas can differ. Verified local queries work independently.",
            10.7,
            color=MUTED,
        )
        self.link("Repository and reproduction instructions", REPO)

    def evidence(self):
        self.page(
            "Verification  /  M7",
            "What we checked",
            "AI assistance supported implementation, SQL review, interface testing and drafting. The artifacts carry the numerical evidence.",
        )
        self.heading("A deployment failure local testing missed")
        self.paragraph(
            "The AI-assisted bundle included the spillover JSON and Markdown. Its allowlist omitted spillover.csv, which the Experiment download button opened. Tests using the complete local build could still pass. A clean GitHub runner used only the published package and raised FileNotFoundError."
        )
        self.paragraph(
            "The repair included the missing CSV and forced tests through the bundled directory for every Experiment and Forecast download control. That test now exercises the same inventory a fresh checkout receives. The separate Node action warning did not cause the failure."
        )
        for label, run in [
            ("Failed clean checkout", 51279573331),
            ("Successful repair at milestone 10", 51283679215),
        ]:
            self.link(f"{label}   /   Actions run {run}", REPO + "/actions/runs/" + str(run))
        self.link("Other observed errors and corrections", REPO + "/blob/main/docs/AI_USAGE.md")
        self.heading("Reproduce on CPU   /   Python 3.12")
        self.paragraph(
            "Keep the original nine files together under the supplied extracted directory. Start in a fresh virtual environment at the checkout root. Run the rebuild in a separate checkout for comparison. Timings and environment metadata can change file digests.",
            10.5,
        )
        self.sql("""python -m pip install -r requirements-dev.txt
python -m pip install -e ".[report]"
python -m zippto_night_owl phase2 --output-dir artifacts
python -m zippto_night_owl bundle --artifact-dir artifacts --output-dir app_data
python -m publication.report
python -m pytest -q
python -m streamlit run streamlit_app.py""")
        self.paragraph(
            "The appendix prints each executed DuckDB query and its official result. The pipeline checks input hashes and refund lineage. Separate Decimal reconciliation uses the rate sheet, raw hour counts and the calendar. The two original-data and ZIP integration tests need a private rebuild. Clean CI uses the public package.",
            10.5,
        )
        self.link("Public report", REPO + "/blob/main/reports/Zippto_Night_Owl_Report.pdf")
        self.link("CFO memo", REPO + "/blob/main/reports/Zippto_Night_Owl_CFO_Memo.pdf")
        self.link("Analysis notebook and input selection", REPO + "/blob/main/docs/KAGGLE.md")
        self.link(
            "Deployment snapshot and file inventory", REPO + "/blob/main/app_data/bundle.json"
        )

    def appendix(self):
        for group in [(1, 2, 3), (4, 5, 6), (7, 8, 9), (10, 11, 12)]:
            self.page(
                "Official SQL  /  M3",
                " + ".join(f"Q{n}" for n in group),
                "Executed DuckDB SQL   /   Fixed question populations   /   Monetary amounts in INR",
            )
            for n in group:
                r = self.q[n - 1]
                self.paragraph(r["id"] + ". " + r["question"], 11.4, color=NAVY, font="B", gap=4)
                self.paragraph(
                    f"{r['population']}   /   {r['unit']}   /   {r['assumptions']}",
                    9.4,
                    color=MUTED,
                    gap=4,
                )
                for row in r["results"]:
                    text = "   •   ".join(
                        f"{k.replace('_', ' ')} {display(v) if not isinstance(v, str) or not v.lstrip('-').replace('.', '', 1).isdigit() else num(v, 4)}"
                        for k, v in row.items()
                    )
                    self.paragraph(text, 10, color=TEAL, font="B", gap=4)
                self.y += 6
                self.sql(r["sql"])
            if 12 in group:
                self.heading("Interpreting the point estimate")
                self.paragraph(
                    "The numerator counts delivered night orders and the denominator includes every assigned user. A positive relative lift alone says nothing about conversion, contribution or the causal effect of access to night operations. See the assignment results and user-level intervals earlier in this report."
                )


def main():
    index = validate(DATA)
    if index["source_digest"] != manifest({})["code_sha256"] or verify_answers(DATA) != 12:
        raise ValueError("Rebuild the snapshot and replay all questions before publishing")
    book = Report("Zippto Night Owl | Economics and experiment")
    book.memo()
    book.scope()
    book.quality()
    book.finance()
    book.cities()
    book.experiment()
    book.persistence()
    book.forecast()
    book.scenarios()
    book.horizons()
    book.outlook()
    book.adjustment()
    book.routing_card()
    book.guide()
    book.evidence()
    book.appendix()
    full = book.finish()
    memo = Report("Zippto Night Owl | CFO memo")
    memo.memo()
    brief = memo.finish()
    (DEST / "Zippto_Night_Owl_Report.pdf").write_bytes(full)
    (DEST / "Zippto_Night_Owl_CFO_Memo.pdf").write_bytes(brief)
    dump(
        DEST / "publication.json",
        {
            "snapshot": checksum(DATA / "bundle.json"),
            "analysis": index["source_digest"],
            "generator": {
                p.name: checksum(p)
                for p in (Path("publication/report.py"), Path("publication/layout.py"))
            },
            "pdfs": {
                p.name: dict(bytes=p.stat().st_size, sha256=checksum(p))
                for p in sorted(DEST.glob("Zippto_Night_Owl_*.pdf"))
            },
        },
    )
    print(book.number, "pages and a one-page memo")


if __name__ == "__main__":
    main()
