"""Backend API for the k8s demo.

Endpoints
  GET /healthz      liveness/readiness probe target
  GET /api/info     which pod answered + app version (shows load balancing across replicas)
  GET /api/quote    a random quote (what the frontend displays)
  GET /metrics      Prometheus metrics (request counts and latency)
"""
import os
import random
import socket
import time

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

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


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    path = request.url.path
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
