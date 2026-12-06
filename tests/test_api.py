def test_health_needs_no_key(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_metrics_require_api_key(client):
    assert client.get("/metrics/revenue").status_code == 401
    assert client.get("/metrics/revenue", headers={"X-API-Key": "wrong"}).status_code == 401


def test_total_revenue(client, auth):
    body = client.get("/metrics/revenue", headers=auth).json()
    assert body["orders"] == 4
    assert body["revenue"] == 17300.0


def test_revenue_date_filter(client, auth):
    body = client.get("/metrics/revenue?start=2026-07-01&end=2026-07-31", headers=auth).json()
    assert body["orders"] == 2
    assert body["revenue"] == 6400.0


def test_revenue_rejects_backwards_range(client, auth):
    r = client.get("/metrics/revenue?start=2026-08-01&end=2026-07-01", headers=auth)
    assert r.status_code == 400


def test_top_products_ranked_by_revenue(client, auth):
    body = client.get("/metrics/top-products?limit=2", headers=auth).json()
    assert [p["product"] for p in body] == ["Smartwatch", "Green Tea 100g"]
    assert body[0]["units"] == 3 and body[0]["revenue"] == 15000.0


def test_top_products_limit_validated(client, auth):
    assert client.get("/metrics/top-products?limit=0", headers=auth).status_code == 422
