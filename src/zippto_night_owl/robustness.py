"""Exploratory prespecified baseline adjustment and two marginal partitions."""

import numpy as np
import pandas as pd
from statsmodels.regression.linear_model import OLS

from .inference import ARMS, Z, compare, holm, split
from .storage import dump, write

OUTCOMES = ("total_variable_contribution", "night_orders")
BANDS = ["0", "1–3", "4+"]


def baseline(users):
    """Only the assigned city and pre-launch delivered order count enter X."""
    x = pd.get_dummies(users[["city"]], drop_first=True, dtype=float)
    x["pre_orders"] = users.pre_orders.astype(float)
    return x - x.mean()


def fit(users, x, metric):
    treatment = (users.experiment_group == ARMS[0]).to_numpy(dtype=float)[:, None]
    cov = x.to_numpy(dtype=float)
    design = np.column_stack((np.ones(len(users)), treatment, cov, cov * treatment))
    return OLS(users[metric].to_numpy(dtype=float), design, missing="raise").fit(
        cov_type="HC3", use_t=False
    )


def unadjusted(users, metric):
    result = compare(split(users), metric)
    return dict(
        difference=result["difference"],
        se=(result["high"] - result["low"]) / (2 * Z),
        low=result["low"],
        high=result["high"],
    )


def adjust(users, metric):
    before = unadjusted(users, metric)
    result = fit(users, baseline(users), metric)
    lo, hi = result.conf_int()[1]
    after = dict(
        difference=float(result.params[1]), se=float(result.bse[1]), low=float(lo), high=float(hi)
    )
    return dict(
        metric=metric,
        raw=before,
        adjusted=after,
        se_reduction_pct=100 * (1 - after["se"] / before["se"]) if before["se"] else None,
    )


def analyze(users):
    split(users)
    if users[["city", "pre_orders"]].isna().any().any() or (users.pre_orders < 0).any():
        raise ValueError("Incomplete baseline")
    correlations = {
        key: users.pre_orders.corr(users[key].astype(float))
        for key in (*OUTCOMES, "night_variable_contribution")
    }
    adjustments = [adjust(users, m) for m in OUTCOMES]
    activity = pd.cut(users.pre_orders, [-1, 0, 3, np.inf], labels=BANDS)
    partitions = {"city": users.city, "pre_orders": activity}
    segments = []
    tests = []
    for partition, labels in partitions.items():
        indicators = pd.get_dummies(labels, drop_first=True, dtype=float)
        k = indicators.shape[1]
        for metric in OUTCOMES:
            fit_all = fit(users, indicators, metric)
            hypothesis = np.eye(len(fit_all.params))[-k:]
            interaction = fit_all.wald_test(hypothesis, scalar=True, use_f=False)
            tests.append(
                dict(
                    partition=partition,
                    metric=metric,
                    df=k,
                    chi2=float(interaction.statistic),
                    p=float(interaction.pvalue),
                )
            )
        for label, group in users.groupby(labels, observed=True):
            counts = {}
            for arm, people in zip(ARMS, split(group), strict=True):
                counts[arm + "_n"] = len(people)
                counts[arm + "_nonbuyers"] = int((people.orders == 0).sum())
                counts[arm + "_no_night"] = int((people.night_orders == 0).sum())
            for metric in OUTCOMES:
                segments.append(
                    dict(
                        partition=partition,
                        segment=label,
                        metric=metric,
                        **counts,
                        small_arm=min(counts[a + "_n"] for a in ARMS) < 500,
                        **unadjusted(group, metric),
                    )
                )
    for item, p in zip(tests, holm([t["p"] for t in tests]), strict=True):
        item["holm_p"] = p
    return dict(
        assigned=len(users),
        nonbuyers=int((users.orders == 0).sum()),
        correlations=correlations,
        adjustments=adjustments,
        interactions=tests,
    ), pd.DataFrame(segments)


def robustness(users, reports):
    info, segments = analyze(users)
    dump(reports / "robustness.json", info)
    write(reports / "segments.csv", segments.to_csv(index=False, lineterminator="\n"))
