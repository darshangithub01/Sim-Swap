from unittest.mock import patch
from urllib.parse import urlparse, parse_qs

from app.routers import auth

def test_set_auth_code():
    auth.set_auth_code("testcode123", "test_scope1 test_scope2")
    assert auth.AUTH_CODE == "testcode123"
    assert auth.AUTH_SCOPES == "test_scope1 test_scope2"

def test_get_auth_code():
    with patch.object(auth, "AUTH_CODE", "testcode123"):
        code = auth.get_auth_code()
    assert code == "testcode123"

def test_clear_auth_code():
    auth.AUTH_CODE = "testcode123"
    auth.AUTH_SCOPES = "test_scope1 test_scope2"
    assert auth.AUTH_CODE is not None and auth.AUTH_SCOPES is not None
    auth.clear_auth_code()
    assert auth.AUTH_CODE is None and auth.AUTH_SCOPES is None

def test_authorize_success_with_state(client):
    query_params = {
        "response_type": "code",
        "client_id": "test_client_id",
        "redirect_uri": "http://localhost/callback",
        "scope": "sim-swap:check sim-swap:retrieve-date",
        "state": "123abc"
    }
    
    with patch.object(auth, "CLIENT_ID",    "test_client_id"), \
         patch.object(auth, "REDIRECT_URI",  "http://localhost/callback"), \
         patch.object(auth, "ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date"):
        res = client.request("GET", "/oauth2/authorize", params=query_params, follow_redirects=False)
    
    assert res.status_code in (302, 307)
    
    loc = res.headers["location"]
    uri = urlparse(loc)
    
    assert uri.scheme == "http"
    assert uri.netloc == "localhost"
    assert uri.path == "/callback"
    
    q = parse_qs(uri.query)
    assert "code" in q
    assert "state" in q
    
    assert q["code"][0] == auth.AUTH_CODE
    assert q["state"][0] == "123abc"
    
def test_authorize_success_without_state(client):
    query_params = {
        "response_type": "code",
        "client_id": "test_client_id",
        "redirect_uri": "http://localhost/callback",
        "scope": "sim-swap:check sim-swap:retrieve-date",
    }
    
    with patch.object(auth, "CLIENT_ID",    "test_client_id"), \
         patch.object(auth, "REDIRECT_URI",  "http://localhost/callback"), \
         patch.object(auth, "ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date"):
        res = client.request("GET", "/oauth2/authorize", params=query_params, follow_redirects=False)
    
    assert res.status_code in (302, 307)
    
    loc = res.headers["location"]
    uri = urlparse(loc)
    
    assert uri.scheme == "http"
    assert uri.netloc == "localhost"
    assert uri.path == "/callback"
    
    q = parse_qs(uri.query)
    assert "code" in q
    assert "state" not in q
    
    assert q["code"][0] == auth.AUTH_CODE
    
def test_authorize_missing_required_params(client):
    # omit everything, FastAPI should return 422 (validation error)
    res = client.get("/oauth2/authorize")
    assert res.status_code == 422
    data = res.json()
    assert data["detail"]
    assert any(err["type"].startswith("missing") for err in data["detail"])
    
def test_authorize_invalid_client_id(client):
    query_params = {
        "response_type": "code",
        "client_id": "wrong_client_id",
        "redirect_uri": "http://localhost/callback",
        "scope": "sim-swap:check sim-swap:retrieve-date",
    }
    
    with patch.object(auth, "CLIENT_ID",    "test_client_id"), \
         patch.object(auth, "REDIRECT_URI",  "http://localhost/callback"), \
         patch.object(auth, "ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date"):
        res = client.get("/oauth2/authorize", params=query_params)
    
    assert res.status_code == 401
    data = res.json()
    assert data["error"] == "invalid_client"
    assert data["error_description"] == "Client authentication failed"

def test_authorize_invalid_redirect_uri(client):
    query_params = {
        "response_type": "code",
        "client_id": "test_client_id",
        "redirect_uri": "http://wrong_redirect_uri/callback",
        "scope": "sim-swap:check sim-swap:retrieve-date",
    }
    
    with patch.object(auth, "CLIENT_ID",    "test_client_id"), \
         patch.object(auth, "REDIRECT_URI",  "http://localhost/callback"), \
         patch.object(auth, "ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date"):
        res = client.get("/oauth2/authorize", params=query_params)
    
    assert res.status_code == 400
    data = res.json()
    assert data["error"] == "invalid_request"
    assert data["error_description"] == "Invalid redirect_uri"

def test_authorize_unsupported_response_type(client):
    query_params = {
        "response_type": "token",
        "client_id": "test_client_id",
        "redirect_uri": "http://localhost/callback",
        "scope": "sim-swap:check sim-swap:retrieve-date",
    }
    
    with patch.object(auth, "CLIENT_ID",    "test_client_id"), \
         patch.object(auth, "REDIRECT_URI",  "http://localhost/callback"), \
         patch.object(auth, "ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date"):
        res = client.get("/oauth2/authorize", params=query_params)
    
    assert res.status_code == 400
    data = res.json()
    assert data["error"] == "unsupported_response_type"
    assert data["error_description"] == "Response type must be 'code'"

def test_authorize_invalid_scope(client):
    query_params = {
        "response_type": "code",
        "client_id": "test_client_id",
        "redirect_uri": "http://localhost/callback",
        "scope": "invalid_scope",
    }
    
    with patch.object(auth, "CLIENT_ID",    "test_client_id"), \
         patch.object(auth, "REDIRECT_URI",  "http://localhost/callback"), \
         patch.object(auth, "ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date"):
        res = client.get("/oauth2/authorize", params=query_params)
    
    assert res.status_code == 400
    data = res.json()
    assert data["error"] == "invalid_scope"
    assert data["error_description"] == "Invalid scope"
        