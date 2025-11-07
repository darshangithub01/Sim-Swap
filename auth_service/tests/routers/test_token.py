from unittest.mock import patch
from urllib.parse import urlparse, parse_qs

from app.routers import auth

def test_token_success(client):
    # Set an auth code that the router should accept
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    data = {
        "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    # Patch environment variables and token creation
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)

    assert res.status_code == 200
    assert res.headers["content-type"] == "application/json"
    
    body = res.json()
    assert body["access_token"] == "test.jwt.token"
    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 3600
    
    # Auth code should be cleared after use
    assert auth.AUTH_CODE is None
    assert auth.AUTH_SCOPES is None

def test_token_invalid_client_id(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    data = {
        "grant_type": "authorization_code",
        "client_id": "wrong_client_id",
        "client_secret": "test_client_secret",
        "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 401
    
    body = res.json()
    assert body["error"] == "invalid_client"
    assert body["error_description"] == "Client authentication failed"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"
    
def test_token_invalid_client_secret(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    data = {
        "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "client_secret": "wrong_client_secret",
        "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 401
    
    body = res.json()
    assert body["error"] == "invalid_client"
    assert body["error_description"] == "Client authentication failed"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"
    
def test_token_invalid_code(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    data = {
        "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        "code": "badcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 400
    
    body = res.json()
    assert body["error"] == "invalid_grant"
    assert body["error_description"] == "Invalid authorization code"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"
    
def test_token_invalid_redirect_uri(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    data = {
        "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        "code": "goodcode",
        "redirect_uri": "http://wrong_redirect_uri/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 400
    
    body = res.json()
    assert body["error"] == "invalid_request"
    assert body["error_description"] == "Invalid redirect_uri"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"

def test_token_unsupported_grant_type(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    data = {
        "grant_type": "client_credentials",
        "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 400
    
    body = res.json()
    assert body["error"] == "unsupported_grant_type"
    assert body["error_description"] == "Grant type must be 'authorization_code'"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"

def test_token_missing_client_secret(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    # Missing client_secret
    data = {
        "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 422  # Unprocessable Entity due to missing form field
    
    body = res.json()
    assert body["detail"][0]["loc"] == ["body", "client_secret"]
    assert body["detail"][0]["msg"] == "Field required"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"
    
def test_token_missing_client_id(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    # Missing client_id
    data = {
        "grant_type": "authorization_code",
        # "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 422
    
    body = res.json()
    assert body["detail"][0]["loc"] == ["body", "client_id"]
    assert body["detail"][0]["msg"] == "Field required"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"

def test_token_missing_code(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    # Missing code
    data = {
        "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        # "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 422
    
    body = res.json()
    assert body["detail"][0]["loc"] == ["body", "code"]
    assert body["detail"][0]["msg"] == "Field required"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"

def test_token_missing_redirect_uri(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    # Missing redirect_uri
    data = {
        "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        "code": "goodcode",
        # "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 422
    
    body = res.json()
    assert body["detail"][0]["loc"] == ["body", "redirect_uri"]
    assert body["detail"][0]["msg"] == "Field required"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"

def test_token_missing_grant_type(client):
    auth.AUTH_CODE = "goodcode"
    auth.AUTH_SCOPES = "sim-swap:check sim-swap:retrieve-date"
    
    # Missing grant_type
    data = {
        # "grant_type": "authorization_code",
        "client_id": "test_client_id",
        "client_secret": "test_client_secret",
        "code": "goodcode",
        "redirect_uri": "http://localhost/callback"
    }
    
    with patch.object(auth, "CLIENT_ID", "test_client_id"), \
         patch.object(auth, "CLIENT_SECRET", "test_client_secret"), \
         patch.object(auth, "REDIRECT_URI", "http://localhost/callback"), \
         patch("app.routers.auth.construct_jwt", return_value="test.jwt.token"):
        res = client.post("/oauth2/token", data=data)
    
    assert res.status_code == 422
    
    body = res.json()
    assert body["detail"][0]["loc"] == ["body", "grant_type"]
    assert body["detail"][0]["msg"] == "Field required"
    
    # Auth code should still be present
    assert auth.AUTH_CODE == "goodcode"
    assert auth.AUTH_SCOPES == "sim-swap:check sim-swap:retrieve-date"
    