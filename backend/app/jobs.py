"""Job status storage in Redis.

The API (producer) and the worker (consumer) are different pods that share nothing except Redis.
Each job is a small Redis hash called  job:<id>  with fields: status, seconds, worker, result ...
status moves through:  queued  ->  running  ->  done
"""
import os
import time

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
JOB_TTL_SECONDS = 3600  # finished jobs disappear from Redis after an hour

_client = None


def get_redis() -> redis.Redis:
    """One shared client per process. Connecting is lazy, so importing this never needs Redis."""
    global _client
    if _client is None:
        _client = redis.Redis.from_url(
            REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return _client


def _key(job_id: str) -> str:
    return f"job:{job_id}"


def create_job(job_id: str, seconds: int) -> None:
    r = get_redis()
    r.hset(_key(job_id), mapping={"status": "queued", "seconds": seconds, "created_at": time.time()})
    r.expire(_key(job_id), JOB_TTL_SECONDS)


def update_job(job_id: str, **fields) -> None:
    r = get_redis()
    r.hset(_key(job_id), mapping=fields)
    r.expire(_key(job_id), JOB_TTL_SECONDS)


def read_job(job_id: str):
    data = get_redis().hgetall(_key(job_id))
    return data or None
