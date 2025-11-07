# Customer API
This is AN API that checks SIM-swap activity within a timeframe.

## Setup

### Environment

Set up a new virtual environment and activate it:

```bash
python -m venv venv
# source venv/bin/activate  # On Linux/MacOS
# or
# venv\Scripts\activate  # On Windows
```
### .env.example 


# Postgres credentials
POSTGRES_USER=postgres
POSTGRES_PASSWORD=mysecret
POSTGRES_DB=SIM_SWAP
POSTGRES_HOST=10.132.28.39        # use "db" inside Docker (matches docker-compose service name)
POSTGRES_PORT=5432

# FastAPI / Customer API
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

RL_DEFAULT=250/second
RL_CHECK=250/second

### Dependencies

Use the `requirements.txt` file to install the necessary dependencies:

```bash
pip install -r requirements.txt
```

.en

## Usage

### Running the Service

To run the customer-api service, use the following command:

```bash
# In the customer-api directory
uvicorn app.main:app
```
The service will be available at `http://localhost:8000`.

### Running Using Docker

# In the customer-api directory
```bash
docker build -t customer-api .
```

```bash
docker run -p 8000:8000 \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=mysecret \
  -e POSTGRES_DB=SIM_SWAP \
  -e POSTGRES_HOST=<db host ip> \
  -e POSTGRES_PORT=5432 \
  -e ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000 \
  -e RL_DEFAULT=250/second \
  -e RL_CHECK=250/second \
  customer-api
```


