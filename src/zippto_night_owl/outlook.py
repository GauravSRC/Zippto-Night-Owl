"""Conditional four-week economics using synchronized night demand paths."""

from decimal import Decimal as D

import numpy as np
import pandas as pd

from .benchmarks import joint
from .config import END, LAUNCH
from .review import read_json
from .scenarios import pool, project
from .storage import dump, write


def calendar(stores, dates):
    if len({r["store_id"] for r in stores}) != len(stores) or len(set(dates)) != len(dates):
        raise ValueError("Duplicate future exposure")
    return pd.DataFrame(
        [
            dict(
                store_id=r["store_id"],
                city=r["city"],
                night=d,
                fixed_cost=D(r["fixed_cost"]) / D(r["nights"]),
            )
            for d in dates
            for r in stores
        ]
    )


def distribution(paths, units, cost):
    # Preserve the same draw index through date and city aggregation.
    amounts = (paths.sum(axis=1) * np.asarray(units)).sum(axis=1) - float(cost)
    lo, hi = np.quantile(amounts, [0.025, 0.975], method="nearest")
    return dict(low95=float(lo), high95=float(hi), break_even_paths=int((amounts >= 0).sum()))


def scenario(rows, multiplier, fee):
    return sum((r["variable"] + r["orders"] * fee) * multiplier - r["fixed"] for r in rows)


def project_cities(stores, exposure, cities, point, paths, cash):
    rows = []
    for i, city in enumerate(cities):
        base = pool([r for r in stores if r["city"] == city])
        costs = exposure.loc[exposure.city == city, "fixed_cost"]
        if not base["orders"] or costs.empty:
            raise ValueError("Cannot estimate a margin or footprint")
        base.update(nights=len(costs), fixed_cost=costs.sum())
        quantity = D(str(point[:, i].sum()))
        result = project(base, cash=cash, multiplier=quantity / base["orders"])
        row = {
            name: float(result[name])
            for name in ("orders", "unit", "fixed", "variable", "contribution")
        }
        target = result["target"]
        rows.append(
            dict(
                city=city,
                **row,
                threshold=result["threshold"],
                gap=float(target - quantity) if target is not None else None,
                **distribution(paths[:, :, i : i + 1], [row["unit"]], row["fixed"]),
            )
        )
    total = {
        key: sum(r[key] for r in rows) for key in ("orders", "variable", "fixed", "contribution")
    }
    amounts = distribution(paths, [r["unit"] for r in rows], total["fixed"])
    grid = [
        dict(volume_pct=m, extra_fee=fee, operating=scenario(rows, m / 100, fee))
        for m in (80, 100, 120, 160)
        for fee in (0, 10, 20, 30)
    ]
    pooled = pool(stores)
    pooled.update(nights=len(exposure), fixed_cost=exposure.fixed_cost.sum())
    approximate = project(pooled, cash=cash, multiplier=D(str(total["orders"])) / pooled["orders"])
    return dict(
        **total,
        **amounts,
        cities=rows,
        grid=grid,
        fee_gap=-total["contribution"] / total["orders"] if total["orders"] else None,
        pooled={
            k: float(approximate[k]) if approximate[k] is not None else None
            for k in ("contribution", "target", "threshold")
        },
    )


def outlook(stores, reports):
    provenance, point, paths = joint(reports)
    if provenance != read_json(reports / "joint_paths.json"):
        raise ValueError("Joint paths do not match the benchmark")
    exposure = calendar(stores, provenance["dates"])
    report = dict(
        start=provenance["dates"][0],
        end=provenance["dates"][-1],
        reference=[str(LAUNCH), str(END)],
        stores=len(stores),
        store_nights=len(exposure),
        path_sha256=provenance["int32_le_sha256"],
        draws=len(paths),
        observed=float(project(pool(stores))["contribution"]),
    )
    for name in ("primary", "cash"):
        report[name] = project_cities(
            stores, exposure, provenance["cities"], point, paths, name == "cash"
        )
    dump(reports / "outlook.json", report)
    write(reports / "future_calendar.csv", exposure.to_csv(index=False, lineterminator="\n"))
    return report
