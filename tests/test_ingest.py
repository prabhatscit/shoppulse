import csv

import pytest
from sqlalchemy import func, select

from shoppulse.db import get_engine, orders
from shoppulse.generate import generate
from shoppulse.ingest import ingest, validate

GOOD = {
    "order_id": "A1",
    "order_date": "2026-06-01",
    "customer_id": "C1",
    "product": "Lamp",
    "category": "Home",
    "quantity": "2",
    "unit_price": "899.0",
}


def test_valid_row_is_cleaned():
    clean, reason = validate(GOOD)
    assert reason is None
    assert clean["quantity"] == 2 and clean["unit_price"] == 899.0


@pytest.mark.parametrize(
    "field,value,expected",
    [
        ("customer_id", "", "missing customer_id"),
        ("order_date", "2026-13-45", "bad date"),
        ("order_date", "2999-01-01", "future date"),
        ("quantity", "two", "quantity not a number"),
        ("quantity", "0", "quantity must be > 0"),
        ("unit_price", "-10", "price must be > 0"),
    ],
)
def test_invalid_rows_are_rejected(field, value, expected):
    clean, reason = validate({**GOOD, field: value})
    assert clean is None
    assert expected in reason


def test_ingest_loads_rejects_and_is_idempotent(tmp_path):
    csv_path = generate(500, tmp_path / "orders.csv")
    engine = get_engine(f"sqlite:///{tmp_path}/t.db")
    rejected = tmp_path / "rejected.csv"

    first = ingest(csv_path, engine, rejected)
    assert first.read == 500
    assert first.loaded + first.rejected == 500
    assert first.rejected > 0
    with rejected.open() as f:
        assert len(list(csv.DictReader(f))) == first.rejected

    second = ingest(csv_path, engine, rejected)
    assert second.loaded == 0
    assert second.skipped == first.loaded
    with engine.connect() as conn:
        assert conn.execute(select(func.count()).select_from(orders)).scalar() == first.loaded
