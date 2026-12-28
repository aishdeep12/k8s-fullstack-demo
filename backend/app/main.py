"""Backend API for the k8s demo.

Endpoints
  GET /healthz      liveness/readiness probe target
  GET /api/info     which pod answered + app version (shows load balancing across replicas)
  GET /api/quote    a random quote (what the frontend displays)
  POST /api/jobs    queue a background job (a Dramatiq worker pod runs it)
  GET /api/jobs/ID  job status: queued -> running -> done
  GET /metrics      Prometheus metrics (request counts, latency, queue depth)
"""
import os
import random
import socket
import time
import uuid

import redis
from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field

from . import jobs
from .tasks import process_job

APP_VERSION = os.getenv("APP_VERSION", "dev")
POD_NAME = socket.gethostname()  # in Kubernetes, the hostname is the pod name

QUOTES = [
    "Kubernetes runs what you declare, not what you hope.",
    "Every pod is cattle, not a pet.",
    "Readiness probes save launches.",
    "If it isn't in Git, it isn't deployed.",
    "Logs tell you what happened; metrics tell you how often.",
]

app = FastAPI(title="demo-backend", version=APP_VERSION)

REQUESTS = Counter("demo_http_requests_total", "HTTP requests", ["path", "status"])
LATENCY = Histogram("demo_http_request_seconds", "HTTP request latency", ["path"])
JOBS_ENQUEUED = Counter("demo_jobs_enqueued_total", "Background jobs queued by the API")
QUEUE_DEPTH = Gauge("demo_queue_depth", "Messages waiting in the Dramatiq 'default' queue")


def _queue_depth() -> float:
    try:
        return float(jobs.get_redis().llen("dramatiq:default"))
    except redis.RedisError:
        return float("nan")  # Redis unreachable: report "unknown", not a fake zero


QUEUE_DEPTH.set_function(_queue_depth)


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    # Use the route TEMPLATE (/api/jobs/{job_id}), not the real URL, so every job id
    # does not create a new metric series.
    route = request.scope.get("route")
    path = getattr(route, "path", request.url.path)
    if path not in ("/metrics", "/healthz"):
        LATENCY.labels(path).observe(time.perf_counter() - start)
        REQUESTS.labels(path, str(response.status_code)).inc()
    return response


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/api/info")
def info():
    return {"pod": POD_NAME, "version": APP_VERSION}


@app.get("/api/quote")
def quote():
    return {"quote": random.choice(QUOTES), "pod": POD_NAME, "version": APP_VERSION}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


class JobRequest(BaseModel):
    seconds: int = Field(default=5, ge=1, le=30, description="how long the fake work takes")


@app.post("/api/jobs", status_code=202)
def create_job(body: JobRequest = JobRequest()):
    """Queue a job and return immediately. A worker pod does the slow part."""
    job_id = uuid.uuid4().hex
    try:
        jobs.create_job(job_id, body.seconds)
        process_job.send(job_id, body.seconds)
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="job queue unavailable")
    JOBS_ENQUEUED.inc()
    return {"id": job_id, "status": "queued", "queued_by": POD_NAME}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    try:
        job = jobs.read_job(job_id)
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="job queue unavailable")
    if job is None:
        raise HTTPException(status_code=404, detail="unknown job (or it expired)")
    return {"id": job_id, **job}
