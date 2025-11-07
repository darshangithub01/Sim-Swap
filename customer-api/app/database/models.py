from sqlalchemy import String, DateTime, Boolean, BigInteger
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.database.database import Base

class Event(Base):
    __tablename__ = "sim_events"  

    event_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    phone_number: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    event_code: Mapped[str] = mapped_column(String(50), nullable=True)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=False), index=True, nullable=False)

    previous_sim_id: Mapped[str] = mapped_column(String(50), nullable=True)
    current_sim_id: Mapped[str] = mapped_column(String(50), nullable=True)
    new_phone_number: Mapped[str] = mapped_column(String(20), nullable=True)  
    is_sim_swap: Mapped[bool] = mapped_column(Boolean, default=False)