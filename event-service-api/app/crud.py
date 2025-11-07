from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app import models, schemas, event_code as code

def create_sim_event(db: Session, event: schemas.SimEventCreate) -> models.SimEvent:
    """
    Inserts a new SIM event into the database.

    Args:
        db (Session): SQLAlchemy session.
        event (SimEventCreate): Pydantic schema for the SIM event.

    Returns:
        SimEvent: SQLAlchemy model instance of the inserted event.

    Raises:
        SQLAlchemyError: If the insertion fails.
        ValueError: If event_code is invalid.
    """
    try:
        # Validate event_code
        if event.event_code not in code.EventCode._value2member_map_:
            raise ValueError(f"Invalid event_code: {event.event_code}")

        # Map Pydantic schema to SQLAlchemy model
        db_event = models.SimEvent(
            phone_number=f"+{event.phone_number.lstrip('+')}",
            event_code=event.event_code,
            event_time=event.event_time,
            previous_sim_id=event.previous_sim_id,
            current_sim_id=event.current_sim_id,
            new_phone_number=f"+{event.new_phone_number.lstrip('+')}" if event.new_phone_number else None,
            is_sim_swap=event.event_code in {
                code.EventCode.SIM_CHANGED.value,
                code.EventCode.SIM_REPLACED.value,
                code.EventCode.NUMBER_PORTED_IN.value,
                code.EventCode.NUMBER_PORTED_OUT.value,
                code.EventCode.NEW_NUMBER_ASSIGNED.value,
                code.EventCode.SERVICE_CREATED.value
            }  # Only these codes are considered SIM swaps
        )

        # Add and commit
        db.add(db_event)
        db.commit()
        db.refresh(db_event)

        return db_event

    except (SQLAlchemyError, ValueError) as e:
        db.rollback()  # Rollback on error
        print(f"Error inserting SIM event: {e}", flush=True)
        raise
