"""Generate a realistic orders CSV, including ~5% deliberately bad rows.

Usage: python -m shoppulse.generate [rows] [output_path]
"""

from __future__ import annotations

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

PRODUCTS = {
    "Electronics": [("Wireless Earbuds", 2499.0), ("Smartwatch", 4999.0), ("Power Bank", 1299.0)],
    "Home": [("Coffee Maker", 3499.0), ("Desk Lamp", 899.0), ("Air Purifier", 8999.0)],
    "Fashion": [("Running Shoes", 2999.0), ("Backpack", 1599.0), ("Sunglasses", 1199.0)],
    "Grocery": [("Green Tea 100g", 349.0), ("Olive Oil 1L", 899.0), ("Basmati Rice 5kg", 749.0)],
}
FIELDS = ["order_id", "order_date", "customer_id", "product", "category", "quantity", "unit_price"]


def make_row(n: int, start: date) -> dict:
    category = random.choice(list(PRODUCTS))
    product, price = random.choice(PRODUCTS[category])
    return {
        "order_id": f"ORD-{n:06d}",
        "order_date": (start + timedelta(days=random.randint(0, 179))).isoformat(),
        "customer_id": f"CUST-{random.randint(1, 1500):05d}",
        "product": product,
        "category": category,
        "quantity": random.choices([1, 2, 3, 4, 5], weights=[60, 20, 10, 6, 4])[0],
        "unit_price": round(price * random.uniform(0.9, 1.1), 2),
    }


def corrupt(row: dict) -> dict:
    """Inject one realistic data-quality problem."""
    problem = random.choice(
        ["missing_customer", "negative_price", "bad_date", "zero_qty", "text_qty"]
    )
    if problem == "missing_customer":
        row["customer_id"] = ""
    elif problem == "negative_price":
        row["unit_price"] = -abs(row["unit_price"])
    elif problem == "bad_date":
        row["order_date"] = random.choice(["2026-13-45", "not-a-date", ""])
    elif problem == "zero_qty":
        row["quantity"] = 0
    else:
        row["quantity"] = "two"
    return row


def generate(rows: int, out: Path, seed: int = 42) -> Path:
    random.seed(seed)
    start = date(2026, 6, 1)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for n in range(1, rows + 1):
            row = make_row(n, start)
            writer.writerow(corrupt(row) if random.random() < 0.05 else row)
    return out


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/orders.csv")
    print(f"Wrote {count} rows to {generate(count, path)}")
