FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app files
COPY event_worker.py event_worker.py
COPY schema.py schema.py

# Use .env-example as default if .env is not provided
ENV PYTHONUNBUFFERED=1

# Run your Kafka consumer
CMD ["python", "event_worker.py"]
