from fastapi import APIRouter
from starlette.responses import PlainTextResponse
from prometheus_client import Counter, generate_latest

router = APIRouter(
    prefix="/metrics",
    tags=["metrics"]
)

REQUEST_COUNT = Counter( "http_requests_total", "Total HTTP requests to /sim_events", ["app"] )

@router.get("/")
def metrics():
    return PlainTextResponse(generate_latest().decode("utf-8"))