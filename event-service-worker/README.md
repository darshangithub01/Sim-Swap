# Event Service Worker

This service consumes sim network events from a Kafka topic and sends them to Event Service API for storage.

## Setup

### Environment

Setup a new virtual environment and activate it:

```bash
python -m venv venv
# source venv/bin/activate  # On Linux/MacOS
# or
# venv\Scripts\activate  # On Windows
```

The service requires the following environment variables to be set in the `.env` file (refer to `.env-example` for guidance):

```bash
# event-service-worker/.env
BOOTSTRAP=localhost:9092
INPUT_TOPIC=network-events
DLQ_TOPIC=network-events-dlq
CONSUMER_GROUP=event-worker-group
AUTO_OFFSET_RESET=earliest
EVENT_WORKER_API=http://localhost:8000/sim_events/
HTTP_TIMEOUT_S=5.0
MAX_RETRIES=3
BACKOFF_BASE_WAIT_TIME_MS=300
```

### Dependencies

Use the `requirements.txt` file to install the necessary dependencies:

```bash
pip install -r requirements.txt
```

## Usage
To run the event service worker, use the following command:

```bash
python event_worker.py
```

This will start the Kafka consumer which listens for events on the specified topic, processes them, and sends them to the Event Service API for storage.

## Run with Docker

### Build image

```bash
docker build -t event-service-worker .
```

### Run container

```bash
docker run --env-file .env -d event-service-worker
```
