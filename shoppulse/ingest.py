"""Validate an orders CSV and load good rows into the database.

Bad rows go to a rejected CSV with the reason. Safe to re-run: existing order_ids are skipped.
Usage: python -m shoppulse.ingest [csv_path]
Exit codes: 0 ok, 2 file not found
"""

from __future__ import annotations

import csv
import logging
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import Engine, insert, select

from shoppulse.config import load_settings
from shoppulse.db import get_engine, init_db, orders
from shoppulse.log import setup_logging

logger = logging.getLogger(__name__)
REQUIRED = [
    "order_id",
    "order_date",
    "customer_id",
    "product",
    "category",
    "quantity",
    "unit_price",
]


@dataclass
class IngestResult:
    read: int = 0
    loaded: int = 0
    rejected: int = 0
    skipped: int = 0


def validate(row: dict) -> tuple[dict | None, str | None]:
    """Return (clean_row, None) if valid, else (None, reason)."""
    for field in REQUIRED:
        if not (row.get(field) or "").strip():
            return None, f"missing {field}"
    try:
        order_date = date.fromisoformat(row["order_date"].strip())
    except ValueError:
        return None, f"bad date: {row['order_date']}"
    if order_date > date.today():
        return None, f"future date: {order_date}"
    try:
        quantity = int(row["quantity"])
    except ValueError:
        return None, f"quantity not a number: {row['quantity']}"
    if quantity <= 0:
        return None, f"quantity must be > 0: {quantity}"
    try:
        unit_price = float(row["unit_price"])
    except ValueError:
        return None, f"price not a number: {row['unit_price']}"
    if unit_price <= 0:
        return None, f"price must be > 0: {unit_price}"
    return {
        "order_id": row["order_id"].strip(),
        "order_date": order_date,
        "customer_id": row["customer_id"].strip(),
        "product": row["product"].strip(),
        "category": row["category"].strip(),
        "quantity": quantity,
        "unit_price": unit_price,
    }, None


def ingest(csv_path: Path, engine: Engine, rejected_path: Path) -> IngestResult:
    init_db(engine)
    result = IngestResult()
    good: list[dict] = []
    rejected_path.parent.mkdir(parents=True, exist_ok=True)

    with engine.connect() as conn:
        existing = set(conn.execute(select(orders.c.order_id)).scalars())

    with (
        csv_path.open(newline="", encoding="utf-8") as src,
        rejected_path.open("w", newline="", encoding="utf-8") as bad,
    ):
        reader = csv.DictReader(src)
        writer = csv.DictWriter(bad, fieldnames=[*REQUIRED, "reason"])
        writer.writeheader()
        for row in reader:
            result.read += 1
            clean, reason = validate(row)
            if reason:
                result.rejected += 1
                writer.writerow({**{k: row.get(k, "") for k in REQUIRED}, "reason": reason})
            elif clean["order_id"] in existing:
                result.skipped += 1
            else:
                existing.add(clean["order_id"])
                good.append(clean)

    if good:
        with engine.begin() as conn:  # one transaction: all rows or none
            conn.execute(insert(orders), good)
    result.loaded = len(good)
    return result


def main() -> int:
    settings = load_settings()
    setup_logging(settings.log_level)
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(settings.data_dir) / "orders.csv"
    if not csv_path.is_file():
        logger.error("File not found: %s", csv_path)
        return 2
    rejected_path = Path(settings.data_dir) / "rejected.csv"
    r = ingest(csv_path, get_engine(settings.database_url), rejected_path)
    logger.info("read=%d loaded=%d rejected=%d skipped=%d", r.read, r.loaded, r.rejected, r.skipped)
    logger.info("Rejected rows written to %s", rejected_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
