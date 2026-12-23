"""Run inference only during offline analysis."""

from math import erfc, sqrt

import pandas as pd

from .economics import records
from .inference import ARMS, DRAWS, SEED, compare, effects, split
from .storage import dump, write


def table(reports, name, rows):
    dump(reports / f"{name}.json", rows)
    write(reports / f"{name}.csv", pd.DataFrame(rows).to_csv(index=False, lineterminator="\n"))


def diagnostics(db, users):
    groups = split(users)
    observed = dict(zip(ARMS, map(len, groups), strict=True))
    expected = len(users) / 2
    chi = sum((n - expected) ** 2 / expected for n in observed.values())
    srm_p = erfc(sqrt(chi / 2))
    fees = records(
        db,
        """select experiment_group,band,delivery_fee,count(*) as orders
        from order_economics where post_launch group by all order by all""",
    )
    violations = sum(
        f["orders"]
        for f in fees
        if f["band"] == "Night"
        and (
            f["delivery_fee"] != 0
            if f["experiment_group"] == "free_delivery"
            else f["delivery_fee"] <= 0
        )
    )
    balance = []
    for name in ["signup_age", "pre_orders", "pre_gmv", "pre_active", *sorted(users.city.unique())]:
        vals = [(g[name] if name in g else g.city.eq(name)).astype(float) for g in groups]
        means = [float(x.mean()) for x in vals]
        sd = sqrt(sum(x.var(ddof=1) for x in vals) / 2)
        smd = (means[0] - means[1]) / sd if sd else None
        balance.append(
            dict(
                covariate=name,
                free_delivery=means[0],
                control=means[1],
                smd=smd,
                flagged=bool(smd is not None and abs(smd) >= 0.1),
            )
        )
    checks = dict(
        assigned=len(users),
        observed=observed,
        expected_each=expected,
        chi_square=chi,
        srm_p=srm_p,
        srm_threshold=0.01,
        srm_flag=srm_p < 0.01,
        assigned_at=str(users.assigned_at.iloc[0].date()),
        fee_distribution=fees,
        night_fee_exceptions=violations,
        bootstrap_draws=DRAWS,
        seed=SEED,
        balance_warnings=sum(r["flagged"] for r in balance),
    )
    return checks, balance


def experiment(db, reports):
    if not db.sql("""select
        count(*)=count(distinct a.customer_id)
        and count(*)=(select count(*) from assignments)
        and count(*)=(select count(*) from customers)
        and count(*)=(select count(*) from user_outcomes)
        and count(distinct assigned_at)=1
        from assignments a join customers using(customer_id)
        join user_outcomes u using(customer_id,experiment_group,assigned_at,city)""").fetchone()[0]:
        raise ValueError("Assignment and outcome keys or dates disagree")
    users = db.table("user_outcomes").df()
    checks, balance = diagnostics(db, users)
    results = effects(users)
    results.append(compare(split(users), "night_sensitivity_variable"))
    dump(reports / "assignment_checks.json", checks)
    table(reports, "balance", balance)
    table(reports, "effects", results)
    lines = [
        "# Free night delivery · intent to treat",
        "",
        f"{checks['assigned']:,} assigned users, including nonbuyers. Both groups could order at night. The experiment varies only the night fee.",
        f"50:50 allocation check p = {checks['srm_p']:.4f} (flag below 0.01). Balance warnings at |SMD| ≥ 0.10 = {checks['balance_warnings']}. Night fee exceptions = {checks['night_fee_exceptions']}.",
        "These checks cannot establish that assignment was flawless.",
        "",
        "| Outcome | Free delivery | Control | Difference [95% CI] | Raw p | Holm p |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        adj = f"{r['holm_p']:.4g}" if r.get("holm_p") is not None else "Exploratory"
        lines.append(
            f"| {r['metric']} | {r['free_delivery_estimate']:.5f} | {r['control_estimate']:.5f} | {r['difference']:.5f} [{r['low']:.5f}, {r['high']:.5f}] | {r['p']:.4g} | {adj} |"
        )
    count, margin, conv, aov, _ = results
    lines += [
        "",
        "Arm conversion estimates are proportions and conversion differences are percentage points. AOV uses gross INR per order. Count and contribution use all assigned users. Sensitivity uses full cash refunds.",
        "",
        f"Night frequency changed by {count['lift_pct']:.2f}% (customer bootstrap 95% interval {count['lift_low']:.2f}% to {count['lift_high']:.2f}%). The estimated variable contribution difference was INR {margin['difference']:+.2f} per assigned user.",
        f"Conversion changed by {conv['difference']:+.3f} percentage points. Gross AOV changed by INR {aov['difference']:+.2f} and can reflect changes in who purchases.",
        "See effects.csv for denominators, raw and adjusted tests, and relative intervals. See bridge.md for operating contribution after shared fixed costs. Allocated costs do not measure causal expense.",
        "",
    ]
    write(reports / "experiment.md", "\n".join(lines))
    return users
