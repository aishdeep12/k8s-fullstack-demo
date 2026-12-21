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


# ---------- background jobs (Dramatiq + Redis) ----------
import time

import dramatiq

from app import jobs
from app.tasks import broker, process_job


def test_create_job_queues_it():
    r = client.post("/api/jobs", json={"seconds": 1})
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "queued"
    status = client.get(f"/api/jobs/{body['id']}").json()
    assert status["status"] == "queued"


def test_job_runs_in_a_worker(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)  # don't really wait
    job_id = client.post("/api/jobs", json={"seconds": 2}).json()["id"]

    worker = dramatiq.Worker(broker, worker_timeout=100)
    worker.start()
    try:
        broker.join(process_job.queue_name)
        worker.join()
    finally:
        worker.stop()

    job = client.get(f"/api/jobs/{job_id}").json()
    assert job["status"] == "done"
    assert job["result"] == "completed 2 steps"
    assert job["worker"]


def test_unknown_job_is_404():
    assert client.get("/api/jobs/does-not-exist").status_code == 404


def test_job_seconds_is_validated():
    assert client.post("/api/jobs", json={"seconds": 999}).status_code == 422


def test_job_ids_do_not_create_metric_series():
    job_id = client.post("/api/jobs", json={"seconds": 1}).json()["id"]
    client.get(f"/api/jobs/{job_id}")
    text = client.get("/metrics").text
    assert job_id not in text
    assert 'path="/api/jobs/{job_id}"' in text
    assert "demo_jobs_enqueued_total" in text
    assert "demo_queue_depth" in text
