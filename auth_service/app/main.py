import os
from fastapi import FastAPI
from dotenv import load_dotenv

from app.routers import auth_router, well_known_router

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI")

app = FastAPI(
    title="OAuth2 Authorization Server",
    description="This is a mock OAuth2 authorization server implemented with FastAPI.",
    version="1.0.0"
)

app.include_router(auth_router) # /oauth2/*
app.include_router(well_known_router) # /.well-known/*