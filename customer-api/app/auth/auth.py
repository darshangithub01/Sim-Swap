from typing import Optional

from fastapi import HTTPException, Request
from app.schemas import SubjectContext, is_e164
from .token_validation import validate_access_token

def _err(status: int, code: str, msg: str) -> None:
    raise HTTPException(
        status_code=status,
        detail={"status": status, "code": code, "message": msg},
    )

async def require_auth(request: Request) -> dict:
    """
    FastAPI dependency that:
      - validates the Authorization: Bearer <jwt> header
      - ensures ALLOWED_SCOPES is present
    Returns decoded claims if successful, else raises HTTPException (401/403).
    """
    auth_header = request.headers.get("authorization")
    claims = validate_access_token(auth_header)          
    return claims

def resolve_subject(
    req_phone: Optional[str],
    x_auth_flow: Optional[str],
    x_sub_msisdn: Optional[str],
) -> SubjectContext:
   
    # 1) Normalize/validate the flow header if provided
    raw_flow = (x_auth_flow or "").strip()
    if raw_flow:
        flow = raw_flow.upper()
        if flow not in ("2L", "3L"):
            _err(422, "INVALID_FLOW", "X-Auth-Flow must be '2L' or '3L'.")
    else:
        # 2) Infer flow when header is missing/blank
        if req_phone:
            flow = "2L"
        elif x_sub_msisdn:
            flow = "3L"
        else:
            _err(
                422,
                "MISSING_IDENTIFIER",
                "Provide phoneNumber for 2L or X-Sub-MSISDN for 3L.",
            )

    # 3) Enforce per-flow contracts and return the resolved subject
    if flow == "2L":
        if not req_phone:
            _err(422, "MISSING_IDENTIFIER", "phoneNumber is required for 2-legged tokens.")
        # E.164 of phoneNumber is validated by Pydantic in the request model.
        return SubjectContext(msisdn=req_phone, flow=flow)

    # flow == "3L"
    if req_phone:
        _err(422, "UNNECESSARY_IDENTIFIER", "phoneNumber must NOT be provided for 3-legged tokens.")
    if not x_sub_msisdn:
        _err(422, "MISSING_IDENTIFIER", "Unable to identify phone number from token.")
    if not is_e164(x_sub_msisdn):
        _err(422, "MISSING_IDENTIFIER", "Token subject (MSISDN) is not valid E.164.")

    return SubjectContext(msisdn=x_sub_msisdn, flow=flow)
