"""The public snapshot contract, shared by the server and builder."""

from pathlib import Path

from .review import REPORT_FILES, read_json
from .storage import checksum

SCHEMA = 3
REPORTS = (
    *REPORT_FILES,
    "assignment_checks.json",
    "balance.csv",
    "effects.csv",
    "effects.json",
    "weekly.json",
    "weekly.csv",
    "novelty.json",
    "novelty.csv",
    "spillover.json",
    "spillover.csv",
    "forecast.json",
    "forecast_daily.csv",
    "forecast_weekly.csv",
    "forecast_total.csv",
    "forecast_metrics.csv",
    "forecast_backtest.csv",
    "forecast.md",
    "daily_demand.csv",
    "spillover.md",
    "association.csv",
    "experiment.md",
    "assistant_evaluation.json",
    "forecast_comparison.csv",
    "interval_quality.csv",
    "joint_paths.json",
    "outlook.json",
    "future_calendar.csv",
    "robustness.json",
    "segments.csv",
)
QUERIES = {
    "order_economics": """
        select 'P'||row_number() over(order by hash(order_id),order_id) as order_id,
          dense_rank() over(order by hash(customer_id),customer_id)::integer as customer_id,
          city,store_id,order_date,post_launch,band,experiment_group,on_time,gross_gmv,
          refunded_gmv,net_gmv,discount,delivery_fee,net_revenue,rider_cost,packaging_cost,
          variable_contribution,sensitivity_variable,allocated_fixed
        from order_economics order by order_date,city,store_id,band,experiment_group,order_id""",
    "stores": "select store_id,city from stores order by store_id",
    "store_nights": "select store_id,city,order_date,fixed_cost,unallocated from store_nights order by store_id,order_date",
    "user_outcomes": "select city,experiment_group,night_orders from user_outcomes order by all",
    "issues": "select issue,affected_rows from issues order by issue",
    "bridge": "select band,orders,on_time_orders,gross_gmv,refunded_gmv,contribution from bridge order by band",
    "city_band": "select city,band,orders,gross_gmv,net_gmv,refunded_gmv,contribution from city_band order by city,band",
}


def members():
    return {f"{name}.parquet" for name in QUERIES} | {f"reports/{name}" for name in REPORTS}


def validate(root):
    root = Path(root)
    index = read_json(root / "bundle.json")
    if index["schema"] != SCHEMA or set(index["files"]) != members():
        raise ValueError("Invalid dashboard schema or inventory")
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    if actual != members() | {"bundle.json"}:
        raise ValueError("Missing or unexpected public file")
    for name, item in index["files"].items():
        if (root / name).stat().st_size != item["bytes"] or checksum(root / name) != item["sha256"]:
            raise ValueError(f"Invalid bundle member {name}")
    if index["source_digest"] != read_json(root / "reports/manifest.json")["code_sha256"]:
        raise ValueError("Analytical digest mismatch")
    return index
