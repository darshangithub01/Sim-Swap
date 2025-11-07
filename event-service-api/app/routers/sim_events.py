# app/api/sim_events.py
from app.config import get_db, get_ddl_db
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.orm import Session
from fastapi_utils.tasks import repeat_every
from app.routers import metrics
from app import crud, schemas
from app.utils import precreate_partitions
from app.core import app

router = APIRouter(
    prefix="/sim_events",
    tags=["sim_events"]
)

@router.post("/", response_model=schemas.SimEventRead, status_code=201)
@app.state.limiter.limit("10000/minute")  # API rate limiting
def create_sim_event_endpoint(
    request: Request,
    event: schemas.SimEventCreate,
    db: Session = Depends(get_db)
) -> schemas.SimEventRead:
    """
    Create a new SIM event in the database.
    """
    try:
        metrics.REQUEST_COUNT.labels(app="event-service-api").inc()
        return crud.create_sim_event(db, event)
    except Exception as e:
        # Log error using print for now
        print(f"Failed to create SIM event: {e}")
        raise HTTPException(status_code=500, detail="Failed to create SIM event")

@repeat_every(seconds=86400, raise_exceptions=True)  # Run once daily
def daily_partition_task() -> None:
    """
    Ensure database partitions exist for the next month.
    Runs automatically once every 24 hours.
    """
    with next(get_ddl_db()) as db:
        try:
            precreate_partitions(db)
            print("Partitions ensured successfully.", flush=True)
        except Exception as e:
            print(f"Error creating partitions: {e}", flush=True)
        finally:
            db.close()
