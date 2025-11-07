from pydantic import BaseModel
from typing import Optional

class AuthRequest(BaseModel):
    client_id: str
    redirect_uri: str
    scope: str
    response_type: str
    state: Optional[str] = None
