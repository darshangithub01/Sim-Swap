from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from unittest.mock import patch
from fastapi import HTTPException

from app.database.models import Event


def _claims(scope="sim-swap:check", **kwargs):
    return {"scope": scope, **kwargs}

def test_check_simswap_true(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add_all([
        Event(
            event_id=str(uuid4()),
            phone_number="+61412345678",
            event_code="ACTIVATION",
            event_time=now - timedelta(hours=1),
            is_sim_swap=True,
        ),
    ])
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345678", "maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 200
    assert r.json() == {"simSwapOccurred": True}
    corr = r.headers.get("x-correlator")
    assert corr and UUID(corr)


def test_check_simswap_false(client, db_session):
    """
    Number exists but no SIM swap in the window -> returns False.
    """
    now = datetime.now(timezone.utc)
    db_session.add_all([
        Event(
            event_id=str(uuid4()),
            phone_number="+61400000000",
            event_code="PROFILE_UPDATE",
            event_time=now - timedelta(hours=2),
            is_sim_swap=False,
        ),
    ])
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61400000000", "maxAge": 6},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 200
    assert r.json() == {"simSwapOccurred": False}


def test_wrong_number_404(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61477777777", "maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 404
    body = r.json()
    assert body.get("code") == "NOT_FOUND"
    
def test_no_number_422(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 422
    body = r.json()
    assert body.get("code") == "MISSING_IDENTIFIER"


def test_invalid_number_400(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "614123", "maxAge": 6},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_ARGUMENT"


def test_invalid_max_age_400(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345678", "maxAge": 0},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_ARGUMENT"

def test_no_max_age_default_to_240_true(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add_all([
        Event(
            event_id=str(uuid4()),
            phone_number="+61412345678",
            event_code="ACTIVATION",
            event_time=now - timedelta(hours=1),
            is_sim_swap=True,
        ),
    ])
    db_session.commit()
    
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345678"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 200
    assert r.json() == {"simSwapOccurred": True}
    corr = r.headers.get("x-correlator")
    assert corr and UUID(corr)

def test_no_max_age_default_to_240_false(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add_all([
        Event(
            event_id=str(uuid4()),
            phone_number="+61412345699",
            event_code="ACTIVATION",
            event_time=now - timedelta(hours=241),
            is_sim_swap=True,
        ),
    ])
    db_session.commit()
    
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345699"},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 200
    assert r.json() == {"simSwapOccurred": False}
    corr = r.headers.get("x-correlator")
    assert corr and UUID(corr)

def test_simswap_true_but_max_age_too_small_returns_false(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add_all([
        Event(
            event_id=str(uuid4()),
            phone_number="+61412345679",
            event_code="SIM_SWAP",
            event_time=now - timedelta(hours=48),
            is_sim_swap=True,
        ),
    ])
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345679", "maxAge": 6},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 200
    assert r.json() == {"simSwapOccurred": False}

def test_invalid_scopes_403(client):
    def missing_scope(*_a, **_k):
        raise HTTPException(status_code=403, detail={
            "status": 403,
            "code": "MISSING_SCOPE",
            "message": "Missing required scope: sim-swap:check",
        })

    with patch("app.auth.auth.validate_access_token", return_value=_claims(scope="openid email profile")), \
         patch("app.routers.check.ensure_scope", side_effect=missing_scope):

        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345678", "maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 403
    assert r.json()["code"] == "MISSING_SCOPE"


def test_expired_token_401(client):
    def expired(_header: str):
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "TOKEN_EXPIRED",
            "message": "Access token is expired",
        })

    with patch("app.auth.auth.validate_access_token", side_effect=expired):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345678", "maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 401
    assert r.json()["code"] == "TOKEN_EXPIRED"


def test_invalid_claims_401(client):
    def invalid(_header: str):
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "INVALID_CLAIMS",
            "message": "Token claims are invalid",
        })

    with patch("app.auth.auth.validate_access_token", side_effect=invalid):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61412345678", "maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )

    assert r.status_code == 401
    assert r.json()["code"] == "INVALID_CLAIMS"

def test_correlator_is_echoed(client, db_session):
    corr = "11111111-2222-3333-4444-555555555555"

    now = datetime.now(timezone.utc)
    db_session.add(Event(
        event_id=str(uuid4()),
        phone_number="+61411111111",
        event_code="PROFILE_UPDATE",
        event_time=now - timedelta(hours=1),
        is_sim_swap=False,
    ))
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61411111111", "maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L", "X-Correlator": corr},
        )
    assert r.status_code == 200
    assert r.headers.get("x-correlator") == corr

def test_max_age_exceeds_operator_policy_400(client):
    with patch("app.auth.auth.validate_access_token", return_value=_claims()):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61422222222", "maxAge": 999999},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 400
    assert r.json().get("code") in {"OUT_OF_RANGE", "INVALID_ARGUMENT"}
    
def test_multiple_scopes_includes_required_scope(client, db_session):
    now = datetime.now(timezone.utc)
    db_session.add(Event(
        event_id=str(uuid4()),
        phone_number="+61433333333",
        event_code="SIM_SWAP",
        event_time=now - timedelta(hours=1),
        is_sim_swap=True,
    ))
    db_session.commit()

    with patch("app.auth.auth.validate_access_token", return_value=_claims(scope="openid email sim-swap:check profile")):
        r = client.post(
            "/check",
            json={"phoneNumber": "+61433333333", "maxAge": 24},
            headers={"Authorization": "Bearer token", "X-Auth-Flow": "2L"},
        )
    assert r.status_code == 200
    assert r.json() == {"simSwapOccurred": True}

