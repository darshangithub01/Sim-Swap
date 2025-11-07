# customer-api/app/retrieve_date/router.py
import os
from uuid import uuid4
from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.auth.auth import resolve_subject, require_auth
from app.schemas import RetrieveDateRequest, RetrieveDateResponse
from app.utils import get_latest_sim_change
from app.schemas import ErrorResponse
from app.auth.token_validation import ensure_scope 

router = APIRouter(prefix="/retrieve-date", tags=["sim-swap"])
RL_RETRIEVE = os.getenv("RL_RETRIEVE", "60/minute")
RETRIEVE_SCOPE = os.getenv("SCOPE_RETRIEVE_DATE", "sim-swap:retrieve-date")

@router.post(
    "/",
    response_model=RetrieveDateResponse,
    response_model_exclude_none=False,
    summary="Get the timestamp of the most recent SIM swap.",
    description=(
        "2-legged phoneNumber REQUIRED (E.164). "
        "3-legged phoneNumber MUST be omitted; MSISDN derived from the token."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Bad Request"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Forbidden"},
        404: {"model": ErrorResponse, "description": "Not Found"},
        422: {"model": ErrorResponse, "description": "Unprocessable Entity"},
    },
)

# Authenticates the request and gets token claims and resolves which phone number (MSISDN) to check.
# Reads the database for the most recent SIM-swap event for that MSISDN. 
# Returns the timestamp in RFC3339 UTC with 'Z' (e.g., 2025-09-26T05:45:53Z) or null if no swap is on record

def post_retrieve_date(
    request: Request,
    payload: RetrieveDateRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),

    x_auth_flow: str | None = Header(default=None, alias="X-Auth-Flow"),
    x_sub_msisdn: str | None = Header(default=None, alias="X-Sub-MSISDN"),
    x_correlator: str | None = Header(default=None, alias="X-Correlator"),
    response: Response = None,
):
    ensure_scope(claims, RETRIEVE_SCOPE)

    token_msisdn = (claims.get("msisdn") or claims.get("sub") or x_sub_msisdn)
    subject = resolve_subject(
        req_phone=payload.phoneNumber,
        x_auth_flow=x_auth_flow,
        x_sub_msisdn=token_msisdn,
    )

    time_stamp = get_latest_sim_change(db, subject.msisdn)

    corr = x_correlator or str(uuid4())
    if response is not None:
        response.headers["x-correlator"] = corr

    return RetrieveDateResponse(phoneNumber=subject.msisdn, latestSimChange=time_stamp)
