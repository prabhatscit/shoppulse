"""Shared test fixtures: a throwaway SQLite database with known data."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert

from shoppulse.api import app, get_db, get_settings
from shoppulse.config import Settings
from shoppulse.db import get_engine, init_db, orders

API_KEY = "test-key"

ROWS = [
    # order_id, date, customer, product, category, qty, price  -> revenue
    ("T1", date(2026, 6, 1), "C1", "Smartwatch", "Electronics", 2, 5000.0),  # 10000
    ("T2", date(2026, 6, 15), "C2", "Desk Lamp", "Home", 1, 900.0),  # 900
    ("T3", date(2026, 7, 1), "C1", "Smartwatch", "Electronics", 1, 5000.0),  # 5000
    ("T4", date(2026, 7, 20), "C3", "Green Tea 100g", "Grocery", 4, 350.0),  # 1400
]


@pytest.fixture
def engine(tmp_path):
    eng = get_engine(f"sqlite:///{tmp_path}/test.db")
    init_db(eng)
    keys = [
        "order_id",
        "order_date",
        "customer_id",
        "product",
        "category",
        "quantity",
        "unit_price",
    ]
    with eng.begin() as conn:
        conn.execute(insert(orders), [dict(zip(keys, r, strict=True)) for r in ROWS])
    return eng


@pytest.fixture
def settings(tmp_path):
    return Settings(
        env="test",
        log_level="INFO",
        data_dir=str(tmp_path),
        database_url=f"sqlite:///{tmp_path}/test.db",
        ask_database_url="",
        api_key=API_KEY,
        anthropic_api_key="",
        llm_model="test-model",
    )


@pytest.fixture
def client(engine, settings):
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_db] = lambda: engine
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def auth():
    return {"X-API-Key": API_KEY}
