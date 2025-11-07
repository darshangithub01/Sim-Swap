import json
import types
import pytest
import event_worker as worker
from unittest.mock import Mock

# This mimics Kafka message that our worker can read during tests. Since our worker expects a message object with certian attributes.
class FakeMessage:
    def __init__(self, value: bytes):
        self.value = value
        self.topic = "network-events"
        self.partition = 0
        self.offset = 0

# It lets us feed a fixed set of fake Kafka messages to the worker without running a real Kafka broker
class AsyncMessageIterator:
    def __init__(self, messages):
        self._iter = iter(messages)

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration

# Pretends as Kafka consumer
class FakeConsumer:
    def __init__(self, messages):
        self._messages = list(messages)
        self.started = False
        self.stopped = False

    async def start(self):
        self.started = True

    async def stop(self):
        self.stopped = True

    def __aiter__(self):
        return AsyncMessageIterator(self._messages)

# pretends to be a Kafka producer
class FakeProducer:
    def __init__(self):
        self.started = False
        self.stopped = False
        self.sent = []  # (topic, bytes)

    async def start(self):
        self.started = True

    async def stop(self):
        self.stopped = True

    async def send_and_wait(self, topic, value):
        self.sent.append((topic, value))


def http_response(status_code: int, text: str = ""):
    def raise_for_status():
        if status_code >= 400:
            raise RuntimeError(f"http {status_code}: {text}")
    return types.SimpleNamespace(
        status_code=status_code,
        text=text,
        raise_for_status=raise_for_status
    )


class FakeHTTPClient:
    def __init__(self, responses=None):
        self.calls = []
        self._responses = list(responses or [])

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False

    async def post(self, url, json=None, timeout=None):
        self.calls.append({"url": url, "json": json, "timeout": timeout})
        if self._responses:
            return self._responses.pop(0)
        return http_response(201, "Created")


def make_event_json() -> bytes:
    body = {
        "event_code": "SIM_REPLACED",
        "phone_number": "61412345678",
        "event_time": "2025-09-25T10:22:33Z",
        "previous_sim_id": "SIM1",
        "current_sim_id": "SIM2",
    }
    import json
    return json.dumps(body).encode("utf-8")


def patch_io(monkeypatch, messages, http_responses=None):
    consumer = FakeConsumer(messages)
    producer = FakeProducer()
    http = FakeHTTPClient(responses=http_responses)
    monkeypatch.setattr(worker, "AIOKafkaConsumer", Mock(return_value=consumer))
    monkeypatch.setattr(worker, "AIOKafkaProducer", Mock(return_value=producer))
    monkeypatch.setattr(worker.httpx, "AsyncClient", Mock(return_value=http))

    return consumer, producer, http

# -----------------------------------------------------Test cases---------------------------------------------------------------------------

#Test case 1:  Valid Kafka message is posted to the Event Worker API (once) and not sent to the DLQ

@pytest.mark.anyio
async def test_valid_event_is_posted(monkeypatch, fast_sleep):
    messages = [FakeMessage(make_event_json())]
    consumer, producer, http = patch_io(
        monkeypatch,
        messages=messages,
        http_responses=[http_response(201, "Created")]
    )

    await worker.run()

    assert consumer.started is True
    assert consumer.stopped is True
    assert len(http.calls) == 1      
    assert producer.sent == []          

# Test case 2: API returns HTTP 400 (request rejected): worker retries up to MAX_RETRIES, then sends to DLQ
@pytest.mark.anyio
async def test_client_error_retries_then_dlq(monkeypatch, fast_sleep):
    # Arrange: valid event; API returns 400 each time then worker will retry then DLQ
    messages = [FakeMessage(make_event_json())]
    kafka_consumer, dlq_producer, http_client = patch_io(
        monkeypatch,
        messages=messages,
        http_responses=[http_response(400, "Bad Request")] * 3
    )
    await worker.run()
    assert len(http_client.calls) >= 2         
    assert len(dlq_producer.sent) == 1          
    _, dlq_payload = dlq_producer.sent[0]
    dlq_record = json.loads(dlq_payload.decode())
    assert dlq_record["error"].startswith("post:")

# Test case 3: # API returns HTTP 500, 503, 502 (server failure): worker retries up to MAX_RETRIES, then sends to DLQ
@pytest.mark.anyio
async def test_server_error_retries_then_dlq(monkeypatch, fast_sleep):
    # valid event; API keeps failing with 5xx worker will retry then send to DLQ
    messages = [FakeMessage(make_event_json())]
    kafka_consumer, dlq_producer, http_client = patch_io(
        monkeypatch,
        messages=messages,
        # 5xx responses to cover all attempts
        http_responses=[http_response(500, "ERR1"), http_response(503, "ERR2"), http_response(502, "ERR3")]
    )
    await worker.run()
    assert len(http_client.calls) >= 2
    assert len(dlq_producer.sent) == 1
    _, dlq_payload = dlq_producer.sent[0]
    dlq_record = json.loads(dlq_payload.decode())
    assert dlq_record["error"].startswith("post:")

# Test case 4: API call times out on first attempt worker retries; still fails event goes to DLQ
@pytest.mark.anyio
async def test_timeout_retries_then_dlq(monkeypatch, fast_sleep):
    messages = [FakeMessage(make_event_json())]
    kafka_consumer, dlq_producer, _ = patch_io(monkeypatch, messages=messages)

    class TimeoutThenFailHTTPClient:
        def __init__(self):
            self.calls = []
            self.has_timed_out_once = False
            self.next_responses = [
                http_response(500, "after-timeout"),
                http_response(500, "still-bad"),
            ]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return False

        async def post(self, url, json=None, timeout=None):
            self.calls.append({"url": url, "json": json, "timeout": timeout})
            if not self.has_timed_out_once:
                self.has_timed_out_once = True
                raise TimeoutError("simulated timeout")
            return self.next_responses.pop(0) if self.next_responses else http_response(500, "no-more")

    http_client = TimeoutThenFailHTTPClient()
    monkeypatch.setattr(worker.httpx, "AsyncClient", Mock(return_value=http_client))
    await worker.run()
    assert len(http_client.calls) >= 3 
    assert len(dlq_producer.sent) == 1
    _, dlq_payload = dlq_producer.sent[0]
    dlq_record = json.loads(dlq_payload.decode())
    assert dlq_record["error"].startswith("post:")

#Test case 5:  Non-JSON payload decode fails and event is sent to DLQ; no HTTP POST attempted
@pytest.mark.anyio
async def test_non_json_payload_goes_to_dlq(monkeypatch, fast_sleep):
    messages = [FakeMessage(b"\xff\x00not-json")]
    kafka_consumer, dlq_producer, http_client = patch_io(monkeypatch, messages=messages)

    await worker.run()

    assert len(http_client.calls) == 0
    assert len(dlq_producer.sent) == 1
    _, dlq_payload = dlq_producer.sent[0]
    dlq_record = json.loads(dlq_payload.decode())
    assert dlq_record["error"].startswith("decode:")

# Test case 6: JSON present but fails schema validation event is sent to DLQ; no HTTP POST attempted
@pytest.mark.anyio
async def test_schema_validation_failure_goes_to_dlq(monkeypatch, fast_sleep):
    bad_event = json.loads(make_event_json().decode())
    bad_event.pop("event_code") 
    messages = [FakeMessage(json.dumps(bad_event).encode())]

    kafka_consumer, dlq_producer, http_client = patch_io(monkeypatch, messages=messages)

    await worker.run()

    assert len(http_client.calls) == 0
    assert len(dlq_producer.sent) == 1
    _, dlq_payload = dlq_producer.sent[0]
    dlq_record = json.loads(dlq_payload.decode())
    assert dlq_record["error"] == "schema_validation_failed"

#Test case 7: DLQ disabled worker handles POST failure without crashing and does not publish to DLQ
@pytest.mark.anyio
async def test_runs_with_dlq_disabled_does_not_crash(monkeypatch, fast_sleep):
    monkeypatch.setenv("DLQ_TOPIC", "")
    monkeypatch.setattr(worker, "DLQ_TOPIC", "")

    # Force a POST failure so the worker would normally DLQ the event
    messages = [FakeMessage(make_event_json())]
    kafka_consumer, dlq_producer, http_client = patch_io(
        monkeypatch,
        messages=messages,
        http_responses=[http_response(500, "ERR")]
    )
    await worker.run()
    # It should attempt the POST, but with DLQ disabled nothing is published 
    assert len(http_client.calls) >= 1
    assert dlq_producer.sent == []  
    assert kafka_consumer.stopped is True 

# Test case 8: Simulate service shutdown. The worker must handle CancelledError and execute its finally block, calling stop() on both the Kafka consumer and the DLQ producer
@pytest.mark.anyio
async def test_graceful_shutdown_stops_clients(monkeypatch):
    import asyncio

    messages = [FakeMessage(make_event_json()), FakeMessage(make_event_json())]
    kafka_consumer, dlq_producer, _ = patch_io(monkeypatch, messages=messages)

    task = asyncio.create_task(worker.run())
    for _ in range(50):
        if kafka_consumer.started:
            break
        await asyncio.sleep(0.01)

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

    assert kafka_consumer.stopped is True
    assert dlq_producer.stopped is True

# Test case 9: Verifies the worker retries exactly MAX_RETRIES and then raises RuntimeError
@pytest.mark.anyio
async def test_post_event_raises_after_max_retries(monkeypatch, fast_sleep):
    class AlwaysFailHTTPClient:
        """Simulates an HTTP client where every POST returns a 500 response."""
        def __init__(self):
            self.calls = 0

        async def post(self, url, json=None, timeout=None):
            self.calls += 1
            return http_response(500, "Simulated server error")

    client = AlwaysFailHTTPClient()
    sample_clean_payload = {
        "event_code": "SIM_REPLACED",
        "phone_number": "61412345678",
    }

    # Expect the worker to give up after MAX_RETRIES and raise RuntimeError.
    with pytest.raises(RuntimeError):
        await worker.post_event(client, sample_clean_payload)
    assert client.calls == worker.MAX_RETRIES

# Test case 10: Test wether worker always completes the shutdown and not crashown.
@pytest.mark.anyio
async def test_shutdown_handles_stop_exceptions(monkeypatch):
    class BadStopConsumer(FakeConsumer):
        async def stop(self):
            self.stopped = True
            raise RuntimeError("consumer stop failed")

    class BadStopProducer(FakeProducer):
        async def stop(self):
            self.stopped = True
            raise RuntimeError("producer stop failed")

    consumer = BadStopConsumer([FakeMessage(make_event_json())])
    producer = BadStopProducer()
    http = FakeHTTPClient([http_response(201, "OK")])

    monkeypatch.setattr(worker, "AIOKafkaConsumer", Mock(return_value=consumer))
    monkeypatch.setattr(worker, "AIOKafkaProducer", Mock(return_value=producer))
    monkeypatch.setattr(worker.httpx, "AsyncClient", Mock(return_value=http))

    await worker.run()
    assert consumer.stopped is True
    assert producer.stopped is True

# Test case: 11 The worker must handle and report that DLQ write failed
@pytest.mark.anyio
async def test_send_to_dlq_returns_false_on_publish_error():
    class FailingProducer(FakeProducer):
        async def send_and_wait(self, topic, value):
            raise RuntimeError("simulated DLQ broker failure")
    dlq_publish_success = await worker.send_to_dlq(
        FailingProducer(),
        {"event_code": "SIM_REPLACED", "phone_number": "61412345678"},
        "unit-test-reason",
    )
    assert dlq_publish_success is False