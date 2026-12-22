"""Execute the fixed question registry against prepared DuckDB relations."""

import json
import re
from importlib.resources import files

import pandas as pd

from .economics import records
from .storage import dump, write

SINCE = "Delivered since launch by original placement (28 Sep–22 Nov 2026 IST)"
RAW = "All raw orders.csv records before exclusions"
REGISTRY = [
    ("Delivered purchases, all 16 weeks", "orders", "Unique non-test parents only."),
    (SINCE, "INR", "Net GMV subtracts linked refunds. Rank descending."),
    (SINCE, "% of orders", "Midnight inclusive to 04:00 exclusive."),
    (SINCE, "INR/order", "Use gross GMV before discounts and refunds."),
    (SINCE, "% of orders", "Delivered minutes at or below each order's promise."),
    (
        SINCE,
        "INR/order",
        "Refunds reduce the goods margin base. Night includes every enabled store-night.",
    ),
    (
        SINCE,
        "INR/night order",
        "Use the primary contribution rule and full city night costs. Exclude undefined ratios when ranking.",
    ),
    (
        SINCE,
        "% of night buyers",
        "Two or more distinct night purchases among customers with at least one.",
    ),
    (SINCE, "% of gross GMV", "Positive magnitude of all linked refunds, including later events."),
    (RAW, "extra rows", "Repeated business IDs after checking canonical equivalence."),
    (RAW, "rows", "Count the raw Z suffix before deduplication."),
    (
        "All assigned users, night purchases since launch",
        "orders/user and % lift",
        "Free delivery vs control, including zero-order users. Point estimate only. A zero control mean yields null lift.",
    ),
]


def query(number):
    path = f"sql/answers/q{number:02d}.sql"
    return path, files(__package__).joinpath(path).read_text(encoding="utf-8").strip()


def display(value):
    if value is None:
        return "Unavailable"
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return f"{value:,}"
    return f"{value:,.6f}".rstrip("0").rstrip(".")


def answer_table(db, root, reports):
    text = (root / "questions.md").read_text(encoding="utf-8")
    prompts = re.findall(r"^(\d+)\.\s+(.+)$", text, re.MULTILINE)
    if [int(n) for n, _ in prompts] != list(range(1, len(REGISTRY) + 1)):
        raise ValueError("Expected questions 1 through 12 in order")
    answers = []
    lines = [
        "# Twelve SQL answers",
        "",
        "Rates pool the counts shown. Undefined ratios display as unavailable. Decimal INR values are stored as exact strings in JSON. SQL paths are relative to the installed package.",
        "",
    ]
    for (num, prompt), (window, unit, note) in zip(prompts, REGISTRY, strict=True):
        path, sql = query(int(num))
        rows = records(db, sql)
        entry = dict(
            id=f"Q{num}",
            question=prompt.replace("**", ""),
            population=window,
            unit=unit,
            assumptions=note,
            sql_file=path,
            sql=sql,
            results=rows,
        )
        answers.append(entry)
        lines += [
            f"## Q{num}. {prompt}",
            "",
            f"{window} · {unit}",
            "",
            note,
            "",
            "| " + " | ".join(rows[0]) + " |",
            "|" + "---|" * len(rows[0]),
        ]
        for row in rows:
            lines.append("| " + " | ".join(map(display, row.values())) + " |")
        lines += [
            "",
            f"<details><summary>{path}</summary>",
            "",
            "\x60\x60\x60sql",
            sql,
            "\x60\x60\x60",
            "",
            "</details>",
            "",
        ]
    dump(reports / "answers.json", answers)
    write(reports / "answers.md", "\n".join(lines))
    flat = [{**a, "results": json.dumps(a["results"], default=str)} for a in answers]
    write(reports / "answers.csv", pd.DataFrame(flat).to_csv(index=False, lineterminator="\n"))
    return answers
