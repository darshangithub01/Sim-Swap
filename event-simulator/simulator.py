import json
import csv
import random
import signal
import sys
import threading
import time
import os
from kafka import KafkaProducer
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

KAFKA_BROKER = os.getenv("KAFKA_BROKER","localhost:30092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC","network-events")

if KAFKA_TOPIC is None:
    print("KAFKA_TOPIC environment variable is not set.")
    sys.exit(1)

if KAFKA_BROKER is None:
    print("KAFKA_BROKER environment variable is not set. Using default \"localhost:9092\"")
    KAFKA_BROKER = "localhost:9092"

#  Initialize Kafka producer
producer = KafkaProducer(
    bootstrap_servers=[KAFKA_BROKER],
    value_serializer=lambda x: json.dumps(x).encode('utf-8'),
    acks=1,
    linger_ms=10
)

# Global run state
running = threading.Event()
running.set()

# Set exit condition on Ctrl+C
def on_sigint(signum, frame):
    running.clear()
signal.signal(signal.SIGINT, on_sigint)
signal.signal(signal.SIGTERM, on_sigint)

def load_csv(path):
    rows = []
    try:
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
        if not rows:
            raise RuntimeError(f"CSV {path} had no data rows")
    except FileNotFoundError as err:
        print(f"Error loading CSV file: {err}", file=sys.stderr)
        sys.exit(1)
    except PermissionError as err:
        print(f"Error loading CSV file: {err}", file=sys.stderr)
        sys.exit(1)
        
    return rows

def main():
    if len(sys.argv) < 2:
        print(f"Usage: python {sys.argv[0]} <csv_path> [rate]", file=sys.stderr)
        sys.exit(1)

    csv_path = sys.argv[1]

    if len(sys.argv) > 2:
        try:
            rate = int(sys.argv[2])
        except ValueError:
            print(f"Invalid rate: {sys.argv[2]!r}", file=sys.stderr)
            sys.exit(1)
    else:
        rate = 50  # default
    
    interval = 1 / rate

    counter = 0
    counter_lock = threading.Lock()

    def add_count(e):
        nonlocal counter
        with counter_lock:
            counter += 1

    rows = load_csv(csv_path)

    def kafka_submit():
        rec = random.choice(rows)
        payload = {
            "phone_number": rec.get("phone_number"),
            "event_code": rec.get("event_code"),
            "event_time": rec.get("event_time"),
            "previous_sim_id": rec.get("previous_sim_id") or None,
            "current_sim_id": rec.get("current_sim_id") or None,
            "new_phone_number": rec.get("new_phone_number") or None,
        }

        f = producer.send(KAFKA_TOPIC, payload)
        f.add_callback(add_count)
        f.add_errback(lambda e: print(f"Error sending message: {e}", file=sys.stderr))
    
    print(f"Sending messages at ~{rate} tps. Press Ctrl+C to stop.")
    start_time = time.perf_counter()
    while running.is_set():
        kafka_submit()
        time.sleep(interval)
        
    print("Producer stopped.")
    producer.flush()
    producer.close()

    print(f"Sent {counter} messages in {time.perf_counter() - start_time:.2f} seconds.")

if __name__ == "__main__":
    main()
