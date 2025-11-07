from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core import app
from app.config import Base, ddl_engine
from app.routers import sim_events_router, metrics_router, daily_partition_task

# Create all tables defined in SQLAlchemy models
Base.metadata.create_all(bind=ddl_engine)

# Global Exception Handlers
@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """
    Handle rate limiting errors globally.
    """
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded. Try again later."},
    )

# Include API Routers
app.include_router(sim_events_router)
app.include_router(metrics_router)

# Startup Tasks
app.add_event_handler("startup", daily_partition_task)
