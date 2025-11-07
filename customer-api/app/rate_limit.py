from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from fastapi import Request
from . import config

# Key: prefer subscriber MSISDN (per-subscriber quotas), else client IP
def client_or_subject(request: Request) -> str:
    return request.headers.get(config.HDR_SUB_MSISDN) or get_remote_address(request)

# NOTE:
# If RL_DEFAULT is falsy/None, pass empty list to avoid accidental global cap.
_default_limits = [config.RL_DEFAULT] if config.RL_DEFAULT else []

limiter = Limiter(
    key_func=client_or_subject,
    default_limits=_default_limits
)

def add_rate_limit_middleware(app):
    """Attach SlowAPI middleware and stash limiter on app.state."""
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

__all__ = ["limiter", "add_rate_limit_middleware", "RateLimitExceeded"]
