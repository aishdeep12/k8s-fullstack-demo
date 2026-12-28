"""Background tasks, run by the worker pods (NOT by the API pods).

The API calls  process_job.send(...)  which puts a message in Redis and returns at once.
A worker started with   dramatiq app.tasks   picks the message up and runs the function below.
"""
import os
import socket
import time

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from dramatiq.brokers.stub import StubBroker

from .jobs import REDIS_URL, update_job

# Tests set USE_STUB_BROKER=1 so they need no Redis; everywhere else we use the real broker.
if os.getenv("USE_STUB_BROKER") == "1":
    broker = StubBroker()
else:
    broker = RedisBroker(url=REDIS_URL)
dramatiq.set_broker(broker)


@dramatiq.actor(max_retries=3)
def process_job(job_id: str, seconds: int) -> None:
    """Pretend to do slow work (think: OCR a document, call an LLM, build an embedding)."""
    update_job(job_id, status="running", worker=socket.gethostname(), started_at=time.time())
    for _ in range(seconds):
        time.sleep(1)
    update_job(
        job_id,
        status="done",
        result=f"completed {seconds} steps",
        finished_at=time.time(),
    )
