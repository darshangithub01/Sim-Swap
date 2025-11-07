import base64
import json
from pathlib import Path
import jwt

from app.utils import jwt_tools

BASE_DIR = Path(__file__).resolve().parent.parent.parent
PUBLIC_KEY_PATH = BASE_DIR / "public_key.pub"

def test_get_jwks_returns_expected_shape_and_values():
    jwks = jwt_tools.get_jwks()

    js = jwks.body.decode("utf-8")
    data = json.loads(js)
    assert "keys" in data and isinstance(data["keys"], list) and len(data["keys"]) == 1
    
    k = data["keys"][0]
    assert k["kty"] == "RSA"
    assert isinstance(k["n"], str) and k["n"]
    assert isinstance(k["e"], str) and k["e"]
    assert k["use"] == "sig"
    assert k["alg"].startswith("RS")
    assert isinstance(k["kid"], str) and k["kid"]


def test_construct_jwt_is_signed_and_has_expected_claims():
    token = jwt_tools.construct_jwt("sim-swap:check sim-swap:retrieve-date")
    
    with open(PUBLIC_KEY_PATH, "r", encoding="utf-8") as f:
        public_pem = f.read()

    parts = token.split(".")
    assert len(parts) == 3

    # Decode & verify signature with our generated public key
    payload = jwt.decode(
        token,
        public_pem,
        algorithms=["RS256"],
        options={"verify_aud": False}
    )

    assert payload["iss"] == "https://auth_dummy.com"
    assert payload["aud"] == "dummy_client_id"
    assert payload["sub"] == "1234567890"
    assert payload["scope"] == "sim-swap:check sim-swap:retrieve-date"
    assert isinstance(payload["iat"], int) and isinstance(payload["exp"], int)
    # exp should be 1 hour after iat
    assert payload["exp"] - payload["iat"] == 3600

    header_json = json.loads(
        base64.urlsafe_b64decode(parts[0] + "==").decode("utf-8")
    )
    assert header_json["alg"] == "RS256"
    assert header_json["typ"] == "JWT"
    assert header_json["kid"] != ""
