import os
import time
import requests
import jwt
from jwt.algorithms import RSAAlgorithm
from fastapi import HTTPException

# Configuration settings for token validation
AUTH_ISSUER = os.getenv("AUTH_ISSUER")
EXPECTED_AUDIENCE = os.getenv("EXPECTED_AUDIENCE", "dummy_client_id")    
JWKS_ENDPOINT = os.getenv("JWKS_ENDPOINT", f"{AUTH_ISSUER}/.well-known/jwks.json")
ACCEPTED_ALGORITHM = os.getenv("ACCEPTED_ALGORITHM", "RS256")
ALLOWED_SCOPES = os.getenv("ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date")
CLOCK_SKEW_SECONDS = int(os.getenv("CLOCK_SKEW_SECONDS", "30"))
JWKS_CACHE_TTL = int(os.getenv("JWKS_CACHE_TTL", "3600"))

# local inmemory cache for jwks to keep track when it was last fetched.
_cached_jwks = None
_cached_jwks_time = 0.0


def fetch_jwks() -> dict:
    global _cached_jwks, _cached_jwks_time
    now = time.time()
    if _cached_jwks is None or (now - _cached_jwks_time) > JWKS_CACHE_TTL:
        try:
            resp = requests.get(JWKS_ENDPOINT, timeout=5)
            resp.raise_for_status()
            _cached_jwks = resp.json()
            _cached_jwks_time = now
        except Exception as e:
            raise HTTPException(status_code=500, detail={
                "status": 500,
                "code": "JWKS_FETCH_ERROR",
                "message": f"Failed to fetch JWKS: {e}"
            })
    return _cached_jwks

def get_public_key_by_kid(kid: str):
    def _find_key(jwks: dict, kid_value: str):
        for key in jwks.get("keys", []):
            if key.get("kid") == kid_value:
                return key
        return None

    jwks = fetch_jwks()
    jwk = _find_key(jwks, kid)
    if not jwk:
        global _cached_jwks_time
        _cached_jwks_time = 0
        jwks = fetch_jwks()
        jwk = _find_key(jwks, kid)

    if not jwk:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "UNKNOWN_KID",
            "message": f"No key found in JWKS for kid='{kid}'"
        })

    try:
        return RSAAlgorithm.from_jwk(jwk)
    except Exception as e:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "JWK_PARSE_ERROR",
            "message": f"Failed to parse JWK: {e}"
        })

def validate_access_token(auth_header: str) -> dict:
    """Validate Authorization: Bearer <jwt> and return its claims."""
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "MISSING_TOKEN",
            "message": "Authorization Bearer token is required"
        })

    token = auth_header.split(" ", 1)[1].strip()
    try:
        header = jwt.get_unverified_header(token)
    except Exception:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "INVALID_HEADER",
            "message": "Token header is invalid or malformed"
        })

    alg = header.get("alg")
    kid = header.get("kid")
    if alg != ACCEPTED_ALGORITHM:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "BAD_ALGORITHM",
            "message": f"Unexpected signing algorithm '{alg}'"
        })
    if not kid:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "MISSING_KID",
            "message": "Token header missing key id (kid)"
        })

    public_key = get_public_key_by_kid(kid)

    try:
        claims = jwt.decode(
            token,
            key=public_key,
            algorithms=[ACCEPTED_ALGORITHM],
            audience=EXPECTED_AUDIENCE,
            issuer="https://auth_dummy.com",
            options={"require": ["iss", "aud", "exp", "iat"]},
            leeway=CLOCK_SKEW_SECONDS,
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "TOKEN_EXPIRED",
            "message": "Access token has expired"
        })
    except jwt.InvalidIssuerError:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "INVALID_ISSUER",
            "message": "Invalid token issuer"
        })
    except jwt.InvalidAudienceError:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "INVALID_AUDIENCE",
            "message": "Invalid token audience"
        })
    except Exception as e:
        raise HTTPException(status_code=401, detail={
            "status": 401,
            "code": "INVALID_TOKEN",
            "message": f"Token verification failed: {e}"
        })

    return claims

def ensure_scope(claims: dict, required_scope: str) -> None:
    """Ensure the token contains the required scope."""
    raw = claims.get("scope") or claims.get("scp") or ""
    if isinstance(raw, str):
        scopes = set(raw.split())
    elif isinstance(raw, list):
        scopes = set(raw)
    else:
        scopes = set()

    if required_scope not in scopes:
        raise HTTPException(status_code=403, detail={
            "status": 403,
            "code": "MISSING_SCOPE",
            "message": f"Missing required scope: {required_scope}"
        })
