"""Database access. One schema that works on SQLite (local) and Postgres (Docker/cloud)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import (
    Column,
    Date,
    Engine,
    Float,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
)

metadata = MetaData()

orders = Table(
    "orders",
    metadata,
    Column("order_id", String(32), primary_key=True),
    Column("order_date", Date, nullable=False, index=True),
    Column("customer_id", String(32), nullable=False),
    Column("product", String(100), nullable=False, index=True),
    Column("category", String(50), nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("unit_price", Float, nullable=False),
)


def get_engine(database_url: str) -> Engine:
    """Create an engine; makes the folder for a local SQLite file if needed."""
    if database_url.startswith("sqlite:///"):
        Path(database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(database_url, pool_pre_ping=True)


def init_db(engine: Engine) -> None:
    """Create tables if they do not exist (safe to call repeatedly)."""
    metadata.create_all(engine)
