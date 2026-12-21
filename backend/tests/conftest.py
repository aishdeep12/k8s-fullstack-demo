"""Test setup: no real Redis, no real broker.

- USE_STUB_BROKER=1 makes app.tasks use Dramatiq's in-memory StubBroker.
- fakeredis stands in for the Redis server that stores job status.
This file is loaded by pytest BEFORE any test imports app.main.
"""
import os

os.environ["USE_STUB_BROKER"] = "1"

import fakeredis
import pytest

from app import jobs


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch):
    client = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(jobs, "_client", client)
    return client
