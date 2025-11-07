import os
import threading
import secrets
from fastapi import APIRouter, Depends, Form
from fastapi.responses import RedirectResponse
from dotenv import load_dotenv

from app.schemas import AuthRequest, TokenResponse
from app.utils.jwt_tools import construct_jwt
from app.utils.errors import oauth_json_error

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI")
ALLOWED_SCOPES = os.getenv("ALLOWED_SCOPES", "sim-swap:check sim-swap:retrieve-date")

AUTH_CODE_LOCK = threading.Lock()
AUTH_CODE: str | None = None
AUTH_SCOPES: str | None = None

def set_auth_code(code: str, scopes: str):
    global AUTH_CODE
    global AUTH_SCOPES
    with AUTH_CODE_LOCK:
        AUTH_CODE = code
        AUTH_SCOPES = " ".join(scopes.split())

def get_auth_code() -> str | None:
    with AUTH_CODE_LOCK:
        return AUTH_CODE
    
def clear_auth_code():
    global AUTH_CODE
    global AUTH_SCOPES
    with AUTH_CODE_LOCK:
        AUTH_CODE = None
        AUTH_SCOPES = None

router = APIRouter(prefix="/oauth2", tags=["oauth2"])

@router.get("/authorize")
def request_auth(auth_request: AuthRequest = Depends()) -> RedirectResponse:
    if auth_request.client_id != CLIENT_ID:
        return oauth_json_error("invalid_client", "Client authentication failed", status_code=401)
    
    if auth_request.redirect_uri != REDIRECT_URI:
        return oauth_json_error("invalid_request", "Invalid redirect_uri", status_code=400)
    
    if auth_request.response_type != "code":
        return oauth_json_error("unsupported_response_type", "Response type must be 'code'", status_code=400)
    
    input_scopes = set(auth_request.scope.split())
    valid_scopes = set(ALLOWED_SCOPES.split())
    if not input_scopes.issubset(valid_scopes):
        return oauth_json_error("invalid_scope", "Invalid scope", status_code=400)

    code = secrets.token_urlsafe(32)
    set_auth_code(code, auth_request.scope)

    return RedirectResponse(url=f"{auth_request.redirect_uri}?code={code}{f'&state={auth_request.state}' if auth_request.state else ''}")

@router.post("/token")
def request_token(
    client_id: str = Form(...),
    client_secret: str = Form(...),
    code: str = Form(...),
    redirect_uri: str = Form(...),
    grant_type: str = Form(...)
) -> TokenResponse:
    if grant_type != "authorization_code":
        return oauth_json_error("unsupported_grant_type", "Grant type must be 'authorization_code'", status_code=400)
    
    if redirect_uri != REDIRECT_URI:
        return oauth_json_error("invalid_request", "Invalid redirect_uri", status_code=400)
    
    if client_id != CLIENT_ID or client_secret != CLIENT_SECRET:
        return oauth_json_error("invalid_client", "Client authentication failed", status_code=401)
    
    if get_auth_code() != code:
        return oauth_json_error("invalid_grant", "Invalid authorization code", status_code=400)
    
    auth_scopes = AUTH_SCOPES
    clear_auth_code()

    # Generate JWT token
    jwt_token = construct_jwt(auth_scopes)

    return TokenResponse(
        access_token=jwt_token,
        token_type="Bearer",
        expires_in=3600
    )
