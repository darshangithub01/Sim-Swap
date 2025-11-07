from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional, Union
from datetime import datetime, date, time, timezone

class NetworkEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone_number: str = Field(min_length=9, max_length=13)
    event_code: str = Field(min_length=1, max_length=50)
    event_time: datetime
    previous_sim_id: Optional[str] = None
    current_sim_id: Optional[str] = None
    new_phone_number: Optional[str] = None

    @field_validator("event_time", mode="before")
    @classmethod
    def parse_event_time(cls, raw_value: Union[str, int, float, datetime, time]) -> datetime:
        """
        Convert different possible input formats into a proper UTC datetime.

        Accepted formats:
        - ISO datetime strings (e.g. "2025-09-08T12:30:00Z")
        - Plain time strings (e.g. "03:30 PM", "15:30:00") combined with today's date
        - Epoch seconds (int/float, e.g. 1694153400)
        - datetime/time objects
        """
        # Case 1: Already a datetime
        if isinstance(raw_value, datetime):
            return raw_value.astimezone(timezone.utc) if raw_value.tzinfo else raw_value.replace(tzinfo=timezone.utc)

        # Case 2: A time object (combine with today's date)
        if isinstance(raw_value, time):
            today_datetime = datetime.combine(date.today(), raw_value)
            return today_datetime.replace(tzinfo=timezone.utc)

        # Case 3: Epoch seconds (int or float)
        if isinstance(raw_value, (int, float)):
            return datetime.fromtimestamp(raw_value, tz=timezone.utc)

        # Case 4: A string
        if isinstance(raw_value, str):
            value_str = raw_value.strip()
            try:
                if value_str.endswith("Z"):
                    return datetime.fromisoformat(value_str.replace("Z", "+00:00")).astimezone(timezone.utc)
                dateTime = datetime.fromisoformat(value_str)
                return dateTime.astimezone(timezone.utc) if dateTime.tzinfo else dateTime.replace(tzinfo=timezone.utc)
            except ValueError:
                pass
            possible_formats = ["%I:%M:%S %p", "%I:%M %p", "%H:%M:%S", "%H:%M"]
            for format in possible_formats:
                try:
                    parsed_time = datetime.strptime(value_str, format).time()
                    combined = datetime.combine(date.today(), parsed_time)
                    return combined.replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
            raise ValueError(f"Unsupported event_time format: {value_str}")
        raise TypeError(f"Unsupported type for event_time: {type(raw_value)}")
