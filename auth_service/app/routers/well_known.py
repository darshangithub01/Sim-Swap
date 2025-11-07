from fastapi import APIRouter
from app.utils.jwt_tools import get_jwks as get_jwks_util


router = APIRouter(prefix="/.well-known", tags=[".well-known"])

@router.get("/jwks.json")
def get_jwks():
    return get_jwks_util()
