from fastapi import FastAPI
from . import config
from .rate_limit import add_rate_limit_middleware
from .utils.errors import register_error_handlers
from .routers import check_router, metrics_router, retrieve_date_router

app = FastAPI(
    title=config.APP_TITLE,
    version=config.APP_VERSION,
    description=config.APP_DESCRIPTION,
)

# CORS
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        config.HDR_CORRELATOR,
        config.HDR_AUTH_FLOW,
        config.HDR_SUB_MSISDN,
    ],
    expose_headers=[config.HDR_CORRELATOR],
)

# Rate limiting
add_rate_limit_middleware(app)

# Error handlers
register_error_handlers(app)

# Routers
app.include_router(metrics_router)         # /metrics
app.include_router(retrieve_date_router)   # /retrieve-date
app.include_router(check_router)           # /check

# Health root
@app.get("/", include_in_schema=False)
def root():
    return {"message": "Customer API is running"}


