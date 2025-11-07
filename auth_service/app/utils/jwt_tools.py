import os
from fastapi.responses import JSONResponse
import jwt
import time
from pathlib import Path
import json
import base64
import hashlib
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric import rsa

BASE_DIR = Path(__file__).resolve().parent.parent.parent

with open(os.path.join(BASE_DIR, "private_key.pem"), "r", encoding="utf-8") as key_file:
    private_key = key_file.read()
    

def construct_jwt(scopes: str) -> str:

    header = {
        "alg": "RS256",
        "typ": "JWT",
        "kid": JWKS["keys"][0]["kid"]
    }

    now = int(time.time())

    payload = {
        "iss": "https://auth_dummy.com",
        "aud": "dummy_client_id",
        "sub": "1234567890",
        "scope": scopes,
        "iat": now,
        "exp": now + 3600 # Token valid for 1 hour
    }

    jwt_token = jwt.encode(payload, private_key, algorithm="RS256", headers=header)

    return jwt_token

PUBLIC_KEY_PATH = BASE_DIR / "public_key.pub"

def _b64url_uint(i: int) -> str:
    length = (i.bit_length() + 7) // 8
    return base64.urlsafe_b64encode(i.to_bytes(length, "big")).rstrip(b"=").decode("ascii")

def _kid(n_b64: str, e_b64: str) -> str:
    jwk_thumb = {"e": e_b64, "kty": "RSA", "n": n_b64}
    canon = json.dumps(jwk_thumb, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canon).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

def _load_rsa_numbers_from_pem(pem_bytes: bytes) -> tuple[int, int]:
    pub = load_pem_public_key(pem_bytes)
    if not isinstance(pub, rsa.RSAPublicKey):
        raise ValueError("Provided public key is not RSA.")
    nums = pub.public_numbers()
    return nums.n, nums.e

# Read and parse the RSA public key once at import time
with open(PUBLIC_KEY_PATH, "rb") as f:
    pem_data = f.read()
    _n, _e = _load_rsa_numbers_from_pem(pem_data)
    _n_b64 = _b64url_uint(_n)
    _e_b64 = _b64url_uint(_e)
    _kid_string = _kid(_n_b64, _e_b64)

# Build JWKS payload
JWKS = {
    "keys": [
        {
            "kty": "RSA",
            "n": _n_b64,
            "e": _e_b64,
            "alg": "RS256",   # adjust if you sign with a different RSA alg
            "use": "sig",
            "kid": _kid_string,
        }
    ]
}

def get_jwks() -> dict:
    return JSONResponse(content=JWKS)
