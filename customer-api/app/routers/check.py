from uuid import uuid4
from fastapi import APIRouter, Depends, Header, Response, Request
from sqlalchemy.orm import Session


from app.database.database import get_db, Base, engine
from app.schemas import CheckRequest, CheckResponse, ErrorResponse
from app.utils import check_sim_swap
from app.auth.auth import resolve_subject, require_auth
from app.auth.token_validation import ensure_scope
from app.routers import metrics
from app import config
from app.rate_limit import limiter

# Ensure tables exist in dev; for prod, use Alembic migrations
Base.metadata.create_all(bind=engine)

router = APIRouter(prefix="/check", tags=["check"])

@router.post(
    "/",
    response_model=CheckResponse,
    response_model_exclude_none=True,
    summary="Check if SIM swap occurred during the last maxAge hours.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Bad Request",
            "content": {"application/json": {"examples": {
                "INVALID_ARGUMENT": {
                    "summary": "Invalid Argument",
                    "value": {
                        "status": 400,
                        "code": "INVALID_ARGUMENT",
                        "message": "Client specified an invalid argument, request body or query param."
                    },
                },
                "OUT_OF_RANGE": {
                    "summary": "Monitor period exceeds operator policy",
                    "value": {
                        "status": 400,
                        "code": "OUT_OF_RANGE",
                        "message": "Check monitor period could not exceed local regulations ."
                    },
                },
            }}}},
        401: {
            "model": ErrorResponse,
            "description": "Unauthorized",
            "content": {"application/json": {"example": {
                "status": 401,
                "code": "UNAUTHENTICATED",
                "message": "Request not authenticated due to missing, invalid, or expired credentials."
            }}}},
        403: {
            "model": ErrorResponse,
            "description": "Forbidden",
            "content": {"application/json": {"example": {
                "status": 403,
                "code": "PERMISSION_DENIED",
                "message": "Client does not have sufficient permissions to perform this action."
            }}}},
        404: {
            "model": ErrorResponse,
            "description": "Not Found",
            "content": {"application/json": {"example": {
                "status": 404,
                "code": "NOT_FOUND",
                "message": "The specified resource is not found."
            }}}},
        422: {
            "model": ErrorResponse,
            "description": "Unprocessable Content",
            "content": {"application/json": {"example": {
                "status": 422,
                "code": "SERVICE_NOT_APPLICABLE",
                "message": "The service is not available for the provided identifier."
            }}}},
        429: {
            "model": ErrorResponse,
            "description": "Too Many Requests",
            "content": {"application/json": {"example": {
                "status": 429,
                "code": "QUOTA_EXCEEDED",
                "message": "Rejected due to exceeding a business quota limit."
            }}}},
    },
)
@limiter.limit(config.RL_CHECK)
def check(
    request: Request,
    payload: CheckRequest,
    db: Session = Depends(get_db),

    # validates JWT + scope via your auth dependency
    claims: dict = Depends(require_auth),

    x_auth_flow: str | None = Header(default=None, alias=config.HDR_AUTH_FLOW),
    x_sub_msisdn: str | None = Header(default=None, alias=config.HDR_SUB_MSISDN),
    x_correlator: str | None = Header(default=None, alias=config.HDR_CORRELATOR),
    response: Response = None,
):
    # Ensure the token has the right scope
    ensure_scope(claims, config.SCOPE_CHECK)

    token_msisdn = (claims.get("msisdn") or claims.get("sub") or x_sub_msisdn)
    subject = resolve_subject(
        req_phone=payload.phoneNumber,
        x_auth_flow=x_auth_flow,
        x_sub_msisdn=token_msisdn,
    )

    metrics.REQUEST_COUNT.labels(app="customer-api").inc()

    sim_swap = check_sim_swap(db, subject.msisdn, payload.maxAge)

    corr = x_correlator or str(uuid4())
    if response is not None:
        response.headers[config.HDR_CORRELATOR] = corr

    return {"simSwapOccurred": sim_swap}
