from datetime import datetime, timedelta, timezone
from typing import Iterable

from fastapi import HTTPException
from sqlalchemy import select, desc, func
from sqlalchemy.orm import Session

from app.database.models import Event

def prepare_msisdn_query_values(user_msisdn_input: str) -> list[str]:
    """
    Given a user-entered MSISDN (E.164 '+614' or digits-only '614'),
    return the values we should try in the DB so storage style doesn't matter.
    """
    query_values: set[str] = set()
    if not user_msisdn_input:
        return []
    query_values.add(user_msisdn_input)

    if user_msisdn_input.startswith("+"):
        query_values.add(user_msisdn_input[1:])  
    else:
        query_values.add("+" + user_msisdn_input) 

    return list(query_values)

# Check whether there are any recorded events in the database for the given MSISDN. 
# Returns bool True if at least one event exists for any of the provided MSISDN variants, otherwise False
def has_any_events_for_msisdn(db: Session, numbers: Iterable[str]) -> bool:
    query = (
        select(func.count())
        .select_from(Event)
        .where(Event.phone_number.in_(list(numbers)))
    )
    return (db.scalar(query) or 0) > 0

def get_latest_sim_change(db: Session, phone_number: str):
    """
    Retrieve the most recent SIM swap timestamp for a given MSISDN. If there are no events at all for the MSISDN raises 404 NOT_FOUND
    If events exist but none are marked as SIM swap  returns None.
    Otherwise returns the latest SIM swap event timestamp formatted as an RFC3339 UTC string (ending with 'Z')
    
    """
    query_msisdns = prepare_msisdn_query_values(phone_number)
    if not has_any_events_for_msisdn(db, query_msisdns):
        raise HTTPException(
            status_code=404,
            detail={"status": 404, "code": "NOT_FOUND", "message": "Phone number not found"},
        )

    query = (
        select(Event.event_time)
        .where(Event.phone_number.in_(query_msisdns), Event.is_sim_swap == True)
        .order_by(desc(Event.event_time))
        .limit(1)
    )
    date_time = db.scalar(query)
    if not date_time:
        return None  

    if isinstance(date_time, str):
        s = date_time.replace(" ", "T")
        try:
            date_time_obj = datetime.fromisoformat(s)
        except Exception:
            return None
        date_time = date_time_obj

    if date_time.tzinfo is None:
        date_time = date_time.replace(tzinfo=timezone.utc)
    else:
        date_time = date_time.astimezone(timezone.utc)
    return date_time.isoformat().replace("+00:00", "Z")


OPERATOR_RETENTION_HOURS = 100 * 24

def out_of_range(max_age: int):
    if max_age > OPERATOR_RETENTION_HOURS:
        raise HTTPException(
            status_code=400,
            detail={
                "status": 400,
                "code": "OUT_OF_RANGE",
                "message": f"Check monitor period could not exceed local regulations ({OPERATOR_RETENTION_HOURS//24} days).",
            },
        )

def msisdn_variants(e164_or_digits: str) -> list[str]:
    digits = e164_or_digits.lstrip("+")
    return [digits, f"+{digits}"]

def check_sim_swap(db: Session, phone_number: str, max_age_hours: int) -> bool:
    """
    Returns True if a SIM swap was found within the last max_age_hours; else False.
    Raises 400 OUT_OF_RANGE if beyond operator policy.
    Raises 404 NOT_FOUND if phone_number has no records at all.
    """
    out_of_range(max_age_hours)

    variants = msisdn_variants(phone_number)

    # Ensure the phone number exists at all
    exists = db.scalar(
        select(func.count()).select_from(Event).where(Event.phone_number.in_(variants))
    )
    if not exists:
        raise HTTPException(
            status_code=404,
            detail={"status": 404, "code": "NOT_FOUND", "message": "Phone number not found"},
        )

    threshold = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    stmt = (
         select(Event.event_time)
        .where(
            Event.phone_number.in_(variants),
            Event.is_sim_swap == True,
            Event.event_time >= threshold,
        )
        .order_by(desc(Event.event_time))
        .limit(1)
    )
    last_dt = db.scalar(stmt)
    return last_dt is not None
