import sys
import asyncio
from pathlib import Path

import pytest
PROJECT_ROOT = Path(__file__).resolve().parents[1] 
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(autouse=True)
def set_test_env(monkeypatch):
    monkeypatch.setenv("BOOTSTRAP", "kafka:9092")
    monkeypatch.setenv("INPUT_TOPIC", "network-events")
    monkeypatch.setenv("DLQ_TOPIC", "network-events-dlq")
    monkeypatch.setenv("CONSUMER_GROUP", "event-worker-tests")
    monkeypatch.setenv("AUTO_OFFSET_RESET", "earliest")

    monkeypatch.setenv("EVENT_WORKER_API", "http://test.local/api/events")
    monkeypatch.setenv("HTTP_TIMEOUT_S", "0.05")
    monkeypatch.setenv("MAX_RETRIES", "2")            
    monkeypatch.setenv("BACKOFF_BASE_WAIT_TIME_MS", "1")  
    yield


@pytest.fixture
def fast_sleep(monkeypatch):
    async def _no_wait(_seconds):
        return
    monkeypatch.setattr(asyncio, "sleep", _no_wait)

@pytest.fixture
def anyio_backend():
    return "asyncio"