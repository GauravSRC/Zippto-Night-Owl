"""Inspect unfiltered source strings. No eligibility decisions are made here."""

import json
from decimal import Decimal

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from .config import TABLES
from .storage import atomic, dump, save_table, write

COLUMNS = {
    "orders": "order_id customer_id store_id rider_id city created_at source_system status gmv discount delivery_fee promo_code promised_minutes delivered_minutes is_test",
    "customers": "customer_id city signup_date",
    "stores": "store_id city night_enabled",
    "riders": "rider_id city",
    "experiment_assignment": "customer_id experiment_group assigned_at",
    "cost_rider_by_hour": "hour rider_cost_per_order",
}
RATE_KEYS = (
    "gross_margin_on_goods",
    "packaging_cost_per_order",
    "night_store_cost_per_store_per_night_inr",
)


def read_costs(root, hourly):
    sheet = json.loads((root / "cost_sheet.json").read_text(encoding="utf-8"), parse_float=Decimal)
    rates = {}
    for key in RATE_KEYS:
        value = Decimal(str(sheet[key]))
        if not value.is_finite() or value < 0 or value.as_tuple().exponent < -4:
            raise ValueError(f"Invalid cost in {key}")
        rates[key] = value
    if rates[RATE_KEYS[0]] > 1:
        raise ValueError("Margin must be a fraction")
    if sorted(hourly.hour.tolist()) != sorted(map(str, range(24))):
        raise ValueError("Rider cost requires hours 0 through 23 exactly once")
    if not hourly.rider_cost_per_order.str.fullmatch(r"\d+(\.\d{1,4})?").all():
        raise ValueError("Invalid hourly rider cost")
    return rates


def ingest(db, root, output):
    inventory = {}
    for name in TABLES:
        filename = name + ".csv"
        frame = pd.read_csv(root / filename, dtype=str, keep_default_na=False, index_col=False)
        if set(frame.columns) != set(COLUMNS[name].split()) or frame.empty:
            raise ValueError(f"Unexpected schema or empty {name}: {list(frame.columns)}")
        inventory[name] = {
            "rows": len(frame),
            "columns": list(frame.columns),
            "blank": frame.eq("").sum().to_dict(),
        }
        if name != "orders":
            key = COLUMNS[name].split()[0]
            inventory[name].update(key=key, duplicate_keys=int(frame[key].duplicated().sum()))
        if name == "cost_rider_by_hour":
            rates = read_costs(root, frame)
        frame["source_file"] = filename
        frame["source_row"] = frame.index + 1
        path = output / f"raw_{name}.parquet"
        with atomic(path) as temp:
            pq.write_table(
                pa.Table.from_pandas(frame, preserve_index=False), temp, compression="zstd"
            )
        db.read_parquet(str(path)).create_view(f"raw_{name}")
    return inventory, rates


def inspect_orders(db):
    raw = db.table("raw_orders").df()
    exact = raw.duplicated(COLUMNS["orders"].split())
    business = raw.duplicated("order_id")
    utc = raw.created_at.str.endswith("Z")
    legacy = raw.source_system.eq("legacy_pos") & raw.created_at.str.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"
    )
    app = raw.source_system.eq("app") & raw.created_at.str.fullmatch(
        r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d"
    )
    delivered = raw.status.eq("DELIVERED")
    refund = raw.status.eq("REFUNDED")
    gmv = pd.to_numeric(raw.gmv, errors="coerce")
    duration = pd.to_numeric(raw.delivered_minutes, errors="coerce")
    conditions = {
        "raw_rows": raw.order_id.notna(),
        "utc_stamped": utc,
        "exact_extras": exact,
        "order_id_extras": business,
        "variant_extras": business & ~exact,
        "source_time_mismatch": ~(legacy | app),
        "missing_order_id": raw.order_id.eq(""),
        "invalid_test_flag": ~raw.is_test.isin(["True", "False"]),
        "test_rows": raw.is_test.eq("True"),
        "unknown_status": ~raw.status.isin(["DELIVERED", "CANCELLED", "REFUNDED"]),
        "refund_id_status_mismatch": refund != raw.order_id.str.endswith("-R"),
        "unexpected_gmv_sign": gmv.isna() | (refund & (gmv >= 0)) | (~refund & (gmv <= 0)),
        "no_promo": raw.promo_code.eq(""),
        "missing_duration_structural": ~delivered & raw.delivered_minutes.eq(""),
        "missing_duration_delivered": delivered & duration.isna(),
        "gmv_above_3000_review": gmv.abs() > 3000,
        "duration_above_25_review": duration > 25,
    }
    issues = {name: int(mask.sum()) for name, mask in conditions.items()}
    examples = {
        key: raw.loc[mask, "source_row"].head(3).tolist()
        for key, mask in conditions.items()
        if mask.any()
    }
    variations = raw.loc[raw.order_id.duplicated(keep=False)].groupby("order_id")
    return {
        "issues": issues,
        "example_source_rows": examples,
        "variant_keys": {
            c: int((variations[c].nunique() > 1).sum())
            for c in ("created_at", "city", "source_system")
        },
        "cities": raw.city.value_counts().sort_index().to_dict(),
        "sources": raw.source_system.value_counts().sort_index().to_dict(),
        "status_test": raw.groupby(["status", "is_test"])
        .size()
        .reset_index(name="rows")
        .to_dict("records"),
    }


def audit(db, root, output, reports):
    inventory, rates = ingest(db, root, output)
    result = inspect_orders(db)
    result.update(tables=inventory, costs=rates)
    dump(reports / "audit.json", result)
    counts = pd.DataFrame(result["issues"].items(), columns=["issue", "affected_rows"])
    write(reports / "issues.csv", counts.to_csv(index=False, lineterminator="\n"))
    db.register("issues", counts)
    save_table(db, output, "issues")
    lines = [
        "# Raw quality audit",
        "",
        "Counts overlap. All records are included before deduplication or eligibility filtering.",
        "Source rows count data records from 1, excluding the header. See audit.json for blanks by column and raw spellings.",
        "",
        "| Input | Rows | Key | Extra keys |",
        "|---|---:|---|---:|",
    ]
    for name, info in inventory.items():
        lines.append(
            f"| {name} | {info['rows']:,} | {info.get('key', 'order_id')} | {info.get('duplicate_keys', result['issues']['order_id_extras']):,} |"
        )
    lines += ["", "| Check | Rows | Example source rows |", "|---|---:|---|"]
    for issue, n in result["issues"].items():
        sample = ", ".join(map(str, result["example_source_rows"].get(issue, [])))
        lines.append(f"| {issue} | {n:,} | {sample} |")
    lines += ["", "## Status and test flags", ""]
    for row in result["status_test"]:
        lines.append(
            f"- {row['status']} with is_test={row['is_test']} accounts for {row['rows']:,} rows."
        )
    lines += [
        "",
        "## Repeated IDs and timestamps",
        "",
        "Exact duplicates compare every source field. Variant extras share an ID but differ in at least one raw field. The following key counts can overlap.",
        "",
    ]
    for field, count in result["variant_keys"].items():
        lines.append(f"- {count:,} IDs have multiple {field} values.")
    lines += [
        "",
        "Legacy timestamps must end in Z and app timestamps must be naive IST. UTC count uses the raw suffix.",
        "Blank promo means no promo. Undelivered events can lack duration. Large amounts and long deliveries are review flags only.",
        "Rider prices cover all 24 local hours exactly once. See manifest.json for checksums.",
        "",
    ]
    write(reports / "audit.md", "\n".join(lines))
    return result
