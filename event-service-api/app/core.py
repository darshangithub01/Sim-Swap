from fastapi import FastAPI
from slowapi import Limiter
from slowapi.middleware import SlowAPIMiddleware
from fastapi.requests import Request

# Initialize FastAPI application
app: FastAPI = FastAPI(title="SIM Events API")

# Initialize rate limiter
limiter: Limiter = Limiter(key_func=lambda request: request.client.host)
app.state.limiter = limiter

# Add SlowAPI middleware for rate limiting
app.add_middleware(SlowAPIMiddleware)
