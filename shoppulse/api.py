"""ShopPulse HTTP API.

Run locally:  uvicorn shoppulse.api:app --reload
Docs:         http://localhost:8000/docs
"""

from __future__ import annotations

import secrets
from datetime import date
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from sqlalchemy import Engine, func, select

from shoppulse import __version__
from shoppulse.config import Settings, load_settings
from shoppulse.db import get_engine, init_db, orders

app = FastAPI(title="ShopPulse", version=__version__)


# ---------- dependencies (overridable in tests) ----------


@lru_cache
def get_settings() -> Settings:
    return load_settings()


@lru_cache
def _engine_for(url: str) -> Engine:
    engine = get_engine(url)
    init_db(engine)
    return engine


def get_db(settings: Annotated[Settings, Depends(get_settings)]) -> Engine:
    return _engine_for(settings.database_url)


def require_api_key(
    settings: Annotated[Settings, Depends(get_settings)],
    x_api_key: Annotated[str | None, Header()] = None,
) -> None:
    if not x_api_key or not secrets.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


DB = Annotated[Engine, Depends(get_db)]
PROTECTED = [Depends(require_api_key)]
REVENUE = func.sum(orders.c.quantity * orders.c.unit_price)


# ---------- endpoints ----------


@app.get("/health")
def health(engine: DB) -> dict:
    with engine.connect() as conn:
        conn.execute(select(1))
    return {"status": "ok", "version": __version__}


@app.get("/metrics/revenue", dependencies=PROTECTED)
def revenue(engine: DB, start: date | None = None, end: date | None = None) -> dict:
    if start and end and start > end:
        raise HTTPException(status_code=400, detail="start must be on or before end")
    query = select(func.count(), func.coalesce(REVENUE, 0.0))
    if start:
        query = query.where(orders.c.order_date >= start)
    if end:
        query = query.where(orders.c.order_date <= end)
    with engine.connect() as conn:
        count, total = conn.execute(query).one()
    return {"start": start, "end": end, "orders": count, "revenue": round(float(total), 2)}


@app.get("/metrics/top-products", dependencies=PROTECTED)
def top_products(engine: DB, limit: Annotated[int, Query(ge=1, le=100)] = 10) -> list[dict]:
    revenue_col = REVENUE.label("revenue")
    query = (
        select(
            orders.c.product,
            orders.c.category,
            func.sum(orders.c.quantity).label("units"),
            revenue_col,
        )
        .group_by(orders.c.product, orders.c.category)
        .order_by(revenue_col.desc())
        .limit(limit)
    )
    with engine.connect() as conn:
        rows = conn.execute(query).mappings().all()
    return [{**r, "revenue": round(float(r["revenue"]), 2)} for r in rows]
