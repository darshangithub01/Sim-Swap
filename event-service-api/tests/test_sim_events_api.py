import pytest
from app.utils import get_quarter_dates
from datetime import date

# Test case 1: Valid SIM_REPLACED event is created by the SIM Events API, returns 201, phone is normalized, and the event is flagged as a SIM swap
def test_create_sim_event_201(client):
    payload = {
        "phone_number": "61412345678",
        "event_code": "SIM_REPLACED",
        "event_time": "2025-09-25T10:22:33Z",
        "previous_sim_id": "SIM1",
        "current_sim_id": "SIM2",
    }

    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 201, response.text

    created_event = response.json()
    assert created_event["phone_number"].lstrip("+") == payload["phone_number"].lstrip("+")
    assert created_event["event_code"] == payload["event_code"]
    assert created_event["is_sim_swap"] is True

# Test case 2: Invalid phone number is rejected by the SIM Events API and returns 422 (validation error)
def test_create_sim_event_422_on_bad_number(client):
    bad = {
        "phone_number": "12345",
        "event_code": "SIM_REPLACED",
        "event_time": "2025-09-25T10:22:33Z",
    }
    response = client.post("/sim_events/", json=bad)
    assert response.status_code == 422

# Test case 3: Non SIM swap event code (NUMBER_CHANGED) is created (201) and correctly flagged with is_sim_swap=False
def test_non_sim_swap_code_sets_flag_false(client):
    payload = {
        "phone_number": "61411111111",
        "event_code": "NUMBER_CHANGED",   
        "event_time": "2025-09-25T10:22:33Z",
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 201
    assert response.json()["is_sim_swap"] is False

# Test case 4 : SIM-swap codes return is_sim_swap=True
@pytest.mark.parametrize("event_code", [
    "SIM_CHANGED",
    "SIM_REPLACED",
    "NUMBER_PORTED_IN",
    "NUMBER_PORTED_OUT",
    "NEW_NUMBER_ASSIGNED",
    "SERVICE_CREATED",
])
def test_is_sim_swap_true_codes(client, event_code):
    payload = {
        "phone_number": "61412345678",
        "event_code": event_code,
        "event_time": "2025-09-25T10:22:33Z",
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["is_sim_swap"] is True

# Test case 5: Non SIM swap codes return is_sim_swap=False
import pytest

@pytest.mark.parametrize("event_code", [
    "NUMBER_CHANGED",
    "OWNERSHIP_CHANGED_1",
    "OWNERSHIP_CHANGED_2",
    "SERVICE_DELETED",
])
def test_is_sim_swap_false_codes(client, event_code):
    payload = {
        "phone_number": "61412345678",
        "event_code": event_code,
        "event_time": "2025-09-25T10:22:33Z",
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 201, response.text
    assert response.json()["is_sim_swap"] is False

# Test case 6: Invalid event_code is rejected with 422
def test_create_sim_event_422_on_bad_event_code(client):
    payload = {
        "phone_number": "61412345678",
        "event_code": "NOT_A_REAL_CODE",
        "event_time": "2025-09-25T10:22:33Z",
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 422, response.text

# Test case 7: Missing required fields yields 422
def test_create_sim_event_422_on_missing_event_time(client):
    payload = {
        "phone_number": "61412345678",
        "event_code": "SIM_REPLACED",
        # "event_time" omitted
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 422, response.text

# Test case 8: Invalid new_phone_number pattern yields 422
def test_create_sim_event_422_on_bad_new_phone_number(client):
    payload = {
        "phone_number": "61412345678",
        "event_code": "SIM_REPLACED",
        "event_time": "2025-09-25T10:22:33Z",
        "new_phone_number": "555",  # invalid
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 422, response.text

# Test case 9: new_phone_number is normalized
def test_create_sim_event_normalizes_new_phone_number(client):
    payload = {
        "phone_number": "61412345678",
        "event_code": "SERVICE_CREATED",
        "event_time": "2025-09-25T10:22:33Z",
        "new_phone_number": "61499999999", 
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["new_phone_number"].startswith("+61")
    assert body["new_phone_number"].lstrip("+") == "61499999999"

# Test case 10: CRUD failure surfaces as 500 with expected detail
def test_create_sim_event_crud_failure_returns_500(client, monkeypatch):
    from app import crud

    def explode(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(crud, "create_sim_event", explode, raising=True)

    payload = {
        "phone_number": "61412345678",
        "event_code": "SIM_REPLACED",
        "event_time": "2025-09-25T10:22:33Z",
    }
    response = client.post("/sim_events/", json=payload)
    assert response.status_code == 500
    assert response.json()["detail"] == "Failed to create SIM event"

# Test case 11: /metrics returns Prometheus text and includes http_requests_total for this app
def test_metrics_endpoint_exposes_counters(client):
    payload = {
        "phone_number": "61412345678",
        "event_code": "SIM_REPLACED",
        "event_time": "2025-09-25T10:22:33Z",
    }
    post_resp = client.post("/sim_events/", json=payload)
    assert post_resp.status_code == 201

    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    text = metrics_resp.text
    assert "http_requests_total" in text
    assert 'http_requests_total{app="event-service-api"}' in text

# Test case 12: get_quarter_dates produces correct quarter boundaries
# This test checks that we calculate the start of the current quarter and the next quarter correctly. 
# We need those exact dates to pre-create the right database partitions
def test_get_quarter_dates_boundaries():
    # Jan current 1 Jan, next 1 Apr
    assert get_quarter_dates(date(2025, 1, 15)) == (date(2025,1,1), date(2025,4,1))
    # Jun current 1 Apr, next 1 Jul
    assert get_quarter_dates(date(2025, 6, 10)) == (date(2025,4,1), date(2025,7,1))
    # Oct current 1 Oct, next 1 Jan (next year)
    assert get_quarter_dates(date(2025, 10, 5)) == (date(2025,10,1), date(2026,1,1))


# Test case 13: Ensure get_db hands out a DB session and closes it afterward
def test_config_get_db_closes_session(monkeypatch):
    import app.config as config_module

    class FakeSession:
        def __init__(self):
            self.closed = False
        def close(self):
            self.closed = True

    def fake_session_factory():
        return FakeSession()

    monkeypatch.setattr(config_module, "SessionLocal", fake_session_factory, raising=True)

    db_session_generator = config_module.get_db()
    db_session = next(db_session_generator)
    assert isinstance(db_session, FakeSession)
    db_session_generator.close()
    assert db_session.closed is True

# This test makes sure that when the app opens a database connection it also closes it afterward
# so we don’t leave stray connections that can slow down or crash the database

# Test case 14: Ensure get_ddl_db yields a DDL session and closes it when the generator is closed
def test_config_get_ddl_db_closes_session(monkeypatch):
    import app.config as config_module

    class FakeSession:
        def __init__(self):
            self.closed = False
        def close(self):
            self.closed = True

    def fake_ddl_session_factory():
        return FakeSession()

    monkeypatch.setattr(config_module, "DDLSessionLocal", fake_ddl_session_factory, raising=True)
    ddl_session_generator = config_module.get_ddl_db()
    ddl_session = next(ddl_session_generator)
    assert isinstance(ddl_session, FakeSession)
    ddl_session_generator.close()
    assert ddl_session.closed is True

# Test case 15: Check the /metrics endpoint loads (200 OK), and 
# the app returns a 429 Too many requests error in the expected JSON format when rate limiting applies
def test_main_import_and_rate_limit_handler(monkeypatch):
    from app.routers import sim_events
    monkeypatch.setattr(sim_events, "daily_partition_task", lambda: None, raising=True)

    import app.config as config_mod
    monkeypatch.setattr(config_mod.Base.metadata, "create_all", lambda **kwargs: None, raising=False)

    import importlib, app.main as main_mod
    importlib.reload(main_mod)

    # verify /metrics is live
    from fastapi.testclient import TestClient
    with TestClient(main_mod.app) as http_client:
        metrics_response = http_client.get("/metrics")
        assert metrics_response.status_code == 200
        assert "http_requests_total" in metrics_response.text
    import asyncio
    from starlette.requests import Request

    fake_request = Request(scope={"type": "http", "method": "GET", "path": "/"})
    event_loop = asyncio.new_event_loop()
    try:
        handler_response = event_loop.run_until_complete(
            main_mod.rate_limit_handler(fake_request, None)
        )
    finally:
        event_loop.close()

    assert handler_response.status_code == 429
    assert b"Rate limit exceeded" in handler_response.body


