from typing import Optional
from fastapi.responses import JSONResponse


def oauth_json_error(error: str, description: Optional[str] = None, status_code: int = 400) -> JSONResponse:
    body = {"error": error}
    if description:
        body["error_description"] = description
    return JSONResponse(content=body, status_code=status_code)
