import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator

# Strict E.164 regex (mandatory "+")
E164_REGEX = re.compile(r"^\+[1-9][0-9]{4,14}$")

def is_e164(value: str) -> bool:
    return bool(E164_REGEX.match(value))

def _normalize_msisdn(raw_msisdn: str | None) -> str | None:
    if raw_msisdn is None:
        return None
    # keep only ASCII '+' and digits; strips hidden unicode marks/spaces
    return ''.join(character for character in raw_msisdn if character in '+0123456789')

class CheckRequest(BaseModel):
    # Optional to support 3L (omit phoneNumber) and 2L (provide phoneNumber)
    phoneNumber: Optional[str] = Field(
        default=None,
        description="MSISDN in strict E.164 format (e.g., +61412345678)"
    )
    maxAge: int = Field(
        default=240, ge=1, le=2400,
        description="Hours to check for SIM swap (1..2400)."
    )

    @field_validator("phoneNumber")
    @classmethod
    def _validate_phone(cls, phone_number: Optional[str]) -> Optional[str]:
        if phone_number is None:
            return None
        phone_number = _normalize_msisdn(phone_number)
        if not is_e164(phone_number):
            raise ValueError("Invalid MSISDN: must be strict E.164 (e.g., +61412345678)")
        return phone_number

class CheckResponse(BaseModel):
    simSwapOccurred: bool

class ErrorResponse(BaseModel):
    status: int
    code: str
    message: str

class SubjectContext(BaseModel):
    msisdn: str   # resolved phone number (normalized)
    flow: str     # "2L" or "3L"

#  RetrieveDate schemas
class RetrieveDateRequest(BaseModel):

    phoneNumber: Optional[str] = Field(
        default=None,
        description="MSISDN in strict E.164 format (e.g., +61412345678)."
    )

    @field_validator("phoneNumber")
    @classmethod
    def validate_phone_number_is_e164(cls, phone_number: Optional[str]) -> Optional[str]:
        """Checks that phoneNumber is E.164 (e.g., +61412345678). If provided and invalid, 
        raises ValueError; None is allowed for 3L."""
        if phone_number is None:
            return None
        if not is_e164(phone_number):
            raise ValueError("Invalid MSISDN: must be strict E.164 (e.g., +61412345678)")
        return phone_number


class RetrieveDateResponse(BaseModel):
    """
    Response: the phone number we checked and when its SIM card was last changed. If never changed, latestSimChange is null.
    """
    phoneNumber: str
    latestSimChange: Optional[str] | None

