### Authentication and Authorization
  
## Overview
This API is protected using **OAuth 2.0 Client Credentials** authentication 
and **JWT Bearer tokens**. 

Clients must present a valid access token issued by the Telstra Authorization Server.
Tokens are cryptographically verified by this API using public keys obtained 
from the Authorization Server’s JWKS endpoint.

---
### Token Validation (as implemented in `auth.py`)
1. The API extracts the `Authorization: Bearer <jwt>` header.
2. The JWT header is parsed to obtain the key ID (`kid`) and algorithm (`alg`).
3. The corresponding **public key** is retrieved from the JWKS cache (or refetched).
4. The JWT is verified using:
- **Algorithm**: RS256 (`ACCEPTED_ALGORITHM`)
- **Issuer (`iss`)**: Must match `AUTH_ISSUER`
- **Audience (`aud`)**: Must match `EXPECTED_AUDIENCE`
- **Claims Required**: `iss`, `aud`, `exp`, `iat`
5. The API enforces a **clock skew** of ±30 seconds (`CLOCK_SKEW_SECONDS`).
6. On successful validation, decoded claims are passed downstream.

---
### OAuth2 Flow — Client Credentials
Use the **Client Credentials** flow to obtain an access token.

```
POST https://auth.telstra.com/oauth2/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials
client_id=<your_client_id>
client_secret=<your_client_secret>
scope=sim-swap:check sim-swap:retrieve-date
```

**Successful response:**
```json
{
"access_token": "eyJhbGciOiJSUzI1NiIsImtpZCI6InR0Q0pPaHFtUlIxTlFRMGtsaFR1SW5neWlWeHEwR2ZmdF9NUy16WlRZVm8iLCJ0eXAiOiJKV1QifQ...",
"token_type": "Bearer",
"expires_in": 3600,
"scope": "sim-swap:check sim-swap:retrieve-date"
}
```

---
### Using the Token
Include the token in the `Authorization` header for every request:
```
Authorization: Bearer eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...
```

---
### JWT Signature Verification
The API uses RS256 asymmetric cryptography to verify signatures.
Public keys are fetched from the JWKS endpoint:
```
GET {AUTH_ISSUER}/.well-known/jwks.json
```
These keys are cached in memory for 1 hour (`JWKS_CACHE_TTL`) to reduce network load.

---
### Required Scopes
| Endpoint | Required Scope | Enforced By | Error on Failure |
|-----------|----------------|-------------|------------------|
| `POST /check` | `sim-swap:check` | `ensure_scope(claims, CHECK_SCOPE)` | `403 MISSING_SCOPE` |
| `POST /retrieve-date` | `sim-swap:retrieve-date` | `ensure_scope(claims, RETRIEVE_SCOPE)` | `403 MISSING_SCOPE` |

Example error:
```json
{
"status": 403,
"code": "MISSING_SCOPE",
"message": "Missing required scope: sim-swap:check"
}
```

---

Invalid or conflicting identifiers are rejected with:
```json
{
"status": 422,
"code": "MISSING_IDENTIFIER",
"message": "Provide phoneNumber for 2L or X-Sub-MSISDN for 3L."
}
```

---
### JWT Claim Examples
Example decoded JWT used by this API:
```json
{
"iss": "https://auth.telstra.com",
"aud": "customer-api",
"sub": "client_123",
"scope": "sim-swap:check sim-swap:retrieve-date",
"iat": 1730662500,
"exp": 1730666100,
"msisdn": "+61412345678"
}
```

---
### Common Authentication Errors
| HTTP Code | Code | Message |
|------------|------|----------|
| 401 | `MISSING_TOKEN` | Authorization header is missing |
| 401 | `INVALID_TOKEN` | Token signature verification failed |
| 401 | `TOKEN_EXPIRED` | Token has expired |
| 401 | `INVALID_AUDIENCE` | Token `aud` does not match expected audience |
| 403 | `MISSING_SCOPE` | Required scope missing in `scope` claim |
| 422 | `INVALID_FLOW` | `X-Auth-Flow` must be `2L` or `3L` |
