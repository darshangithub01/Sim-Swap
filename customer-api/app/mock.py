import os
import sys
import asyncio
from itertools import cycle
import httpx
import time

# ============================
# Config
# ============================
AUTHORIZE_URL = "http://localhost:30080/oauth2/authorize"
TOKEN_URL = "http://localhost:30080/oauth2/token"
CHECK_URL = "http://customer.com/check"

CLIENT_ID = "dummy_client_id"
CLIENT_SECRET = "dummy_client_secret"
REDIRECT_URI = "http://example.com/auth/callback"

TPS = 400  # Desired TPS
CONCURRENT_REQUESTS = 50  # Number of concurrent requests per batch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PHONE_FILE = os.path.join(SCRIPT_DIR, "phones.txt")


# ============================
# Get Authorization Code
# ============================
def get_authorization_code():
    import requests
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": "sim-swap:check"
    }
    r = requests.get(AUTHORIZE_URL, params=params, allow_redirects=False)
    if "Location" not in r.headers:
        print("Failed to get redirect")
        sys.exit(1)
    location = r.headers["Location"]
    code = location.split("code=")[-1]
    return code


# ============================
# Exchange for Token
# ============================
def get_access_token(code):
    import requests
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    r = requests.post(TOKEN_URL, data=data)
    if r.status_code != 200:
        print("Token request failed:", r.text)
        sys.exit(1)
    return r.json()["access_token"]


# ============================
# Load Phone Numbers
# ============================
def load_phone_numbers():
    with open(PHONE_FILE, "r") as f:
        content = f.read().strip()
    return content.split(",")


# ============================
# Async Request with Retry & Timing
# ============================
async def send_check_request(phone: str, token: str, client: httpx.AsyncClient, retries: int = 3, delay: float = 0.5):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"phoneNumber": phone.strip(), "maxAge": 24}

    for attempt in range(1, retries + 1):
        start_time = time.perf_counter()
        try:
            response = await client.post(CHECK_URL, json=payload, headers=headers, timeout=10.0)
            elapsed = time.perf_counter() - start_time
            print(f"{phone} -> {response.status_code} (took {elapsed:.3f}s)")
            if response.status_code in {200, 404}:
                return response
        except httpx.RequestError as e:
            elapsed = time.perf_counter() - start_time
            print(f"Attempt {attempt} failed for {phone}: {e} (took {elapsed:.3f}s)")
        if attempt < retries:
            await asyncio.sleep(delay)

    print(f"All {retries} attempts failed for {phone}.")
    return None


# ============================
# Main Runner
# ============================
async def main():
    code = get_authorization_code()
    token = get_access_token(code)
    phones = load_phone_numbers()
    phone_cycle = cycle(phones)  
    interval = 1 / TPS

    async with httpx.AsyncClient(limits=httpx.Limits(max_keepalive_connections=0)) as http_client:
        print(f"Starting mock load at {TPS} TPS...")

        try:
            while True:
                batch = [next(phone_cycle) for _ in range(CONCURRENT_REQUESTS)]
                # fire CONCURRENT_REQUESTS in parallel
                tasks = [send_check_request(phone, token, http_client) for phone in batch]
                await asyncio.gather(*tasks)
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            print("Cancelled — cleaning up")
        except KeyboardInterrupt:
            print("Stopped by user")


if __name__ == "__main__":
    asyncio.run(main())
