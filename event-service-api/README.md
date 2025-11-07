# Event Service API
## Features

FastAPI Endpoints (with Swagger docs)

Automatic database partitioning (daily background task)

Rate limiting (10,000 requests/minute)

Dockerized for simple deployment<br><br>

## API Endpoints
Create SIM Event: POST /sim_events/ <br><br>

## Background Task

- Runs once every 24 hours

- Ensures database partitions exist for the next month <br><br>

## Installation & Setup
Prerequisites

- Python 3.9+

- PostgreSQL (with partitioning enabled)

- Docker <br><br>

## Local Deployment
### 1. Clone repository
- git clone https://github.com/Vidyut03/Sim-Swap-Project<br>
- cd event-service-api

### 2. Create virtual environment & install dependencies
- python -m venv venv<br>
- source venv/bin/activate   # On Windows: venv\Scripts\activate<br>
- pip install -r requirements.txt

### 3. Run FastAPI app
- uvicorn app.core.app:app --reload <br><br>

## Access API Docs:

- Swagger UI → http://127.0.0.1:8000/docs

- ReDoc → http://127.0.0.1:8000/redoc<br><br>


## Running with Docker
### Build image
- docker build -t sim-swap-api .

### Run container
- docker run -d -p 8000:8000 sim-swap-api
