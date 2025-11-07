from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from unittest.mock import patch
from fastapi import HTTPException

from app.database.models import Event


def _claims(scope="sim-swap:retrieve-date", **kwargs):
    return {"scope": scope, **kwargs}

def test_retrieve_date_found(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add(
        Event(
            event_id=str(uuid4()),
            phone_number="+61412300000",
            event_code="SIM_SWAP",
            event_time=now - timedelta(hours=1),
            is_sim_swap=True,
        )
    )

    db_session.add(
        Event(
            event_id=str(uuid4()),
            phone_number="+61412300000",
            event_code="ACTIVATION",
            event_time=now - timedelta(days=2),
            is_sim_swap=True,
        )
    )
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61412300000"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 200
    body = r.json()
    assert body["phoneNumber"] == "+61412300000"
    assert body["latestSimChange"].endswith("Z")
    corr = r.headers.get("x-correlator")
    assert corr and UUID(corr)


def test_retrieve_date_not_found_but_number_exists_returns_null(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add(
        Event(
            event_id=str(uuid4()),
            phone_number="+61499900000",
            event_code="PROFILE_UPDATE",
            event_time=now - timedelta(hours=3),
            is_sim_swap=False,
        )
    )
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61499900000"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 200
    body = r.json()
    assert body["phoneNumber"] == "+61499900000"
    assert body["latestSimChange"] is None


def test_retrieve_date_unknown_number_404(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61477777777"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 404
    assert r.json().get("code") == "NOT_FOUND"

def test_retrieve_date_missing_phone_422(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/retrieve-date/",
            json={},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 422
    assert r.json().get("code") == "MISSING_IDENTIFIER"

def test_retrieve_date_invalid_number_400(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "614123"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_ARGUMENT"


def test_retrieve_date_missing_scope_403(client):
    def missing_scope(*_a, **_k):
        raise HTTPException(
            status_code=403,
            detail={
                "status": 403,
                "code": "MISSING_SCOPE",
                "message": "Missing required scope: sim-swap:retrieve-date",
            },
        )

    with patch("app.auth.auth.validate_access_token", return_value=_claims(scope="openid email profile")), \
         patch("app.routers.retrieve_date.ensure_scope", side_effect=missing_scope):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61412345678"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 403
    assert r.json()["code"] == "MISSING_SCOPE"


def test_retrieve_date_expired_token_401(client):
    def expired(_header: str):
        raise HTTPException(
            status_code=401,
            detail={
                "status": 401,
                "code": "TOKEN_EXPIRED",
                "message": "Access token is expired",
            },
        )

    with patch("app.auth.auth.validate_access_token", side_effect=expired):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61412345678"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 401
    assert r.json()["code"] == "TOKEN_EXPIRED"


def test_retrieve_date_invalid_claims_401(client):
    def invalid(_header: str):
        raise HTTPException(
            status_code=401,
            detail={
                "status": 401,
                "code": "INVALID_CLAIMS",
                "message": "Token claims are invalid",
            },
        )

    with patch("app.auth.auth.validate_access_token", side_effect=invalid):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61412345678"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 401
    assert r.json()["code"] == "INVALID_CLAIMS"


def test_retrieve_date_correlator_is_echoed(client, db_session):
    corr = "11111111-2222-3333-4444-555555555555"
    now = datetime.now(timezone.utc)
    db_session.add(
        Event(
            event_id=str(uuid4()),
            phone_number="+61411111111",
            event_code="SIM_SWAP",
            event_time=now - timedelta(hours=1),
            is_sim_swap=True,
        )
    )
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61411111111"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L", "X-Correlator": corr,},
        )

    assert r.status_code == 200
    assert r.headers.get("x-correlator") == corr


def test_retrieve_date_multiple_scopes_ok(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add(
        Event(
            event_id=str(uuid4()),
            phone_number="+61433333333",
            event_code="SIM_SWAP",
            event_time=now - timedelta(minutes=10),
            is_sim_swap=True,
        )
    )
    db_session.commit()

    with patch(
        "app.auth.auth.validate_access_token",
        return_value=_claims(scope="openid email sim-swap:retrieve-date profile"),
    ):
        r = client.post(
            "/retrieve-date/",
            json={"phoneNumber": "+61433333333"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 200
    assert r.json()["latestSimChange"] is not None
