from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status
from slowapi.errors import RateLimitExceeded
from app import config

def _echo_corr(request: Request, resp: JSONResponse):
    corr = request.headers.get(config.HDR_CORRELATOR)
    if corr:
        resp.headers[config.HDR_CORRELATOR] = corr

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    body = {
        "status": status.HTTP_400_BAD_REQUEST,
        "code": "INVALID_ARGUMENT",
        "message": str(exc.errors()),
    }
    resp = JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=body)
    _echo_corr(request, resp)
    return resp

async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    body = {
        "status": 429,
        "code": "TOO_MANY_REQUESTS",
        "message": "Rate limit exceeded. Try again later.",
    }
    resp = JSONResponse(status_code=429, content=body)
    _echo_corr(request, resp)
    return resp

async def http_exception_handler(request: Request, exc):
    from fastapi import HTTPException
    if isinstance(exc, HTTPException):
        if isinstance(exc.detail, dict):
            code = exc.detail.get("code", "UNKNOWN")
            message = exc.detail.get("message", "")
        elif isinstance(exc.detail, str):
            code = "UNKNOWN"
            message = exc.detail
        else:
            code = "UNKNOWN"
            message = ""

        body = {"status": exc.status_code, "code": code, "message": message}
        resp = JSONResponse(status_code=exc.status_code, content=body)
    else:
        body = {
            "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "code": "INTERNAL",
            "message": "Internal server error",
        }
        resp = JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=body)

    _echo_corr(request, resp)
    return resp

def register_error_handlers(app):
    # Bind handlers to app
    app.add_exception_handler(RequestValidationError, validation_exception_handler)

    # Use SlowAPI's RateLimitExceeded hook (registered explicitly)
    app.add_exception_handler(RateLimitExceeded, rate_limit_handler)

    # Catch-all for HTTPException and everything else
    from fastapi import HTTPException
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, http_exception_handler)
