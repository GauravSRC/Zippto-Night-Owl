"""Independent-arm, customer-level inference. Monetary inputs are already aggregated."""

from math import erfc, sqrt

import numpy as np

ARMS = ("free_delivery", "control")
Z = 1.959963984540054
SEED = 20261223
DRAWS = 2000
METRICS = ("night_orders", "night_variable_contribution", "converted", "night_aov")


def split(users):
    if set(users.experiment_group) != set(ARMS) or not users.customer_id.is_unique:
        raise ValueError("Expected one row per customer and both assignment arms")
    return tuple(users[users.experiment_group == arm].sort_values("customer_id") for arm in ARMS)


def components(group, metric):
    ratio = metric == "night_aov"
    num = group["night_gross_gmv" if ratio else metric].to_numpy(dtype=float)
    den = group.night_orders.to_numpy(dtype=float) if ratio else np.ones(len(group))
    if not np.isfinite(num).all() or not den.sum():
        raise ValueError(f"Unavailable {metric} denominator or outcome")
    estimate = float(num.sum() / den.sum())
    influence = (num - estimate * den) / den.mean()
    return {
        "n": len(group),
        "numerator": float(num.sum()),
        "denominator": int(den.sum()),
        "estimate": estimate,
    }, influence


def compare(groups, metric):
    stats = {}
    variances = []
    for arm, group in zip(ARMS, groups, strict=True):
        if len(group) < 2:
            raise ValueError("At least two users required per arm")
        stats[arm], values = components(group, metric)
        variances.append(float(values.var(ddof=1)) / len(values))
    diff = stats[ARMS[0]]["estimate"] - stats[ARMS[1]]["estimate"]
    se = test_se = sqrt(sum(variances))
    method = "Unequal-variance means, normal approximation"
    if metric == "night_aov":
        method = "User delta method, ratio of sums"
    elif metric == "converted":
        method = "Pooled two-proportion z test, unpooled CI"
        pooled = sum(s["numerator"] for s in stats.values()) / sum(s["n"] for s in stats.values())
        test_se = sqrt(pooled * (1 - pooled) * sum(1 / s["n"] for s in stats.values()))
        se = sqrt(sum(s["estimate"] * (1 - s["estimate"]) / s["n"] for s in stats.values()))
    p = erfc(abs(diff / test_se) / sqrt(2)) if test_se else (1.0 if diff == 0 else None)
    scale = 100 if metric == "converted" else 1
    return dict(
        metric=metric,
        method=method,
        **{f"{arm}_{k}": v for arm, s in stats.items() for k, v in s.items()},
        difference=diff * scale,
        low=(diff - Z * se) * scale,
        high=(diff + Z * se) * scale,
        p=p,
    )


def holm(ps):
    order = np.argsort(ps)
    out = np.zeros(len(ps))
    out[order] = np.minimum(
        1, np.maximum.accumulate(np.asarray(ps)[order] * np.arange(len(ps), 0, -1))
    )
    return out.tolist()


def resample(group, draws, rng):
    data = group[["night_orders", "converted", "night_gross_gmv"]].to_numpy(dtype=float)
    samples = np.empty((draws, 3))
    for start in range(0, draws, 16):
        part = samples[start : start + 16]
        idx = rng.integers(len(data), size=(len(part), len(data)))
        # The same sampled customer indices select all three paired components.
        for col in range(3):
            part[:, col] = data[:, col][idx].sum(axis=1)
    orders, converted, gmv = samples.T
    with np.errstate(invalid="ignore", divide="ignore"):
        return dict(
            night_orders=orders / len(data), converted=converted / len(data), night_aov=gmv / orders
        )


def effects(users, draws=DRAWS, seed=SEED):
    groups = split(users)
    rng = np.random.default_rng(seed)
    treatment, control = (resample(group, draws, rng) for group in groups)
    results = [compare(groups, m) for m in METRICS]
    adjusted = holm([r["p"] if r["p"] is not None else 1 for r in results])
    for r, adj in zip(results, adjusted, strict=True):
        r["holm_p"] = adj if r["p"] is not None else None
        key = r["metric"]
        if key in treatment and r["control_estimate"]:
            with np.errstate(invalid="ignore", divide="ignore"):
                lifts = 100 * (treatment[key] / control[key] - 1)
            valid = lifts[np.isfinite(lifts)]
            r.update(
                lift_pct=100 * (r["free_delivery_estimate"] / r["control_estimate"] - 1),
                valid_draws=len(valid),
            )
            if len(valid):
                r["lift_low"], r["lift_high"] = np.quantile(valid, [0.025, 0.975]).tolist()
    return results
