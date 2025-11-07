from datetime import datetime, timezone
from sqlalchemy import Column, BigInteger, String, Boolean, TIMESTAMP
from sqlalchemy.sql import func
from app.config import Base


class SimEvent(Base):
    """
    SQLAlchemy model for SIM events.
    Stores information about SIM Events.
    """
    __tablename__ = "sim_events"

    event_id: int = Column(BigInteger, primary_key=True, autoincrement=True)
    phone_number: str = Column(String(20), nullable=False, index=True)
    event_code: str = Column(String(50), nullable=False)
    event_time = Column(TIMESTAMP(timezone=True), nullable=False,  default=lambda: datetime.now(timezone.utc))
    previous_sim_id: str = Column(String(50), nullable=True)
    current_sim_id: str = Column(String(50), nullable=True)
    new_phone_number: str = Column(String(20), nullable=True)
    is_sim_swap: bool = Column(Boolean, default=False, nullable=False)
