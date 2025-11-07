from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from app import event_code as event

class SimEventBase(BaseModel):
    phone_number: str = Field(
        ...,
        pattern=r"^\+?61\d{9}$",
        description="Australian phone number format"
    )
    event_code: event.EventCode = Field(
        ...,
        description="Code representing the type of event"
    )
    event_time: datetime = Field(
        ...,
        description="Time of the event"
    )
    previous_sim_id: Optional[str] = Field(
        default=None,
        description="Previous SIM ID (if applicable)"
    )
    current_sim_id: Optional[str] = Field(
        default=None,
        description="Current SIM ID (if applicable)"
    )
    new_phone_number: Optional[str] = Field(
        default=None,
        pattern=r"^\+?61\d{9}$",
        description="Optional Australian phone number"
    )

class SimEventCreate(SimEventBase):
    """Schema for creating a SIM event."""
    pass

class SimEventRead(SimEventBase):
    """Schema for reading a SIM event from DB."""
    event_id: int
    is_sim_swap: bool

    class Config:
        orm_mode = True
