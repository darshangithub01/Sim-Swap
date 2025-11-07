import os
from dotenv import load_dotenv

load_dotenv()

### App metadata ###
APP_TITLE = os.getenv("APP_TITLE", "SIM Swap Customer API - Check Only")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_DESCRIPTION = os.getenv(
    "APP_DESCRIPTION",
    "Customer API that checks SIM-swap activity within a timeframe."
)

### Auth scopes ###
SCOPE_CHECK = os.getenv("SCOPE_CHECK", "sim-swap:check")

### CORS ###
ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost,http://127.0.0.1"
    ).split(",")
    if o.strip()
]

### Rate limiting (SlowAPI) ###
RL_DEFAULT = os.getenv("RL_DEFAULT")  # e.g., "100/minute"
RL_CHECK   = os.getenv("RL_CHECK")    # e.g., "10/minute"

### Headers ###
HDR_AUTH_FLOW   = "X-Auth-Flow"
HDR_SUB_MSISDN  = "X-Sub-MSISDN"
HDR_CORRELATOR  = "X-Correlator"
