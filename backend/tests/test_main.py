from fastapi.testclient import TestClient

from app.main import QUOTES, app

client = TestClient(app)


def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_quote_returns_a_known_quote_and_pod():
    body = client.get("/api/quote").json()
    assert body["quote"] in QUOTES
    assert body["pod"]


def test_metrics_counts_requests():
    client.get("/api/info")
    text = client.get("/metrics").text
    assert 'demo_http_requests_total{path="/api/info",status="200"}' in text
