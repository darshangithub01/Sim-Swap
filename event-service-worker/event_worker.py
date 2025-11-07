import json
import asyncio
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from pydantic import ValidationError
from schema import NetworkEvent
import httpx
import os
from dotenv import load_dotenv
load_dotenv()

BOOTSTRAP = os.getenv("BOOTSTRAP", "kafka-internal:9092")
INPUT_TOPIC = os.getenv("INPUT_TOPIC", "network-events")
DLQ_TOPIC = os.getenv("DLQ_TOPIC", "network-events-dlq")

CONSUMER_GROUP = os.getenv("CONSUMER_GROUP", "event-worker-group")
AUTO_OFFSET_RESET = os.getenv("AUTO_OFFSET_RESET", "earliest")

EVENT_WORKER_API = os.getenv("EVENT_WORKER_API", "http://event-service-api:8000/sim_events/")
HTTP_TIMEOUT_S = float(os.getenv("HTTP_TIMEOUT_S", "5.0"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
BACKOFF_BASE_WAIT_TIME_MS = int(os.getenv("BACKOFF_BASE_WAIT_TIME_MS", "300"))

async def post_event(client, payload):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = await client.post(EVENT_WORKER_API, json=payload, timeout=HTTP_TIMEOUT_S)
            resp.raise_for_status()
            return  
        except Exception as post_error:
            backoff = (BACKOFF_BASE_WAIT_TIME_MS * (2 ** (attempt - 1))) / 1000.0
            print(f"POST attempt {attempt}/{MAX_RETRIES} failed: {post_error} (backing off {backoff:.2f}s)")
            await asyncio.sleep(backoff)
    raise RuntimeError(f"POST failed after {MAX_RETRIES} attempts")

async def send_to_dlq(producer, payload, reason):
    if not producer:
        return False
    try:
        record = {"error": reason, "payload": payload}
        await producer.send_and_wait(DLQ_TOPIC, json.dumps(record).encode())
        return True
    except Exception as error_type:
        return False

async def run() -> None:
    consumer = AIOKafkaConsumer(
        INPUT_TOPIC,
        bootstrap_servers=BOOTSTRAP,
        group_id=CONSUMER_GROUP,
        auto_offset_reset=AUTO_OFFSET_RESET,
        enable_auto_commit=True,
    )
    # if DLQ_TOPIC has a value create producer publish messages into dead letter queue topic network-events-dlq
    if DLQ_TOPIC:
        dlq_producer = AIOKafkaProducer(bootstrap_servers=BOOTSTRAP)
    else:
        dlq_producer = None

    await consumer.start()

    if dlq_producer:
        await dlq_producer.start()

    """
    Below block is intended to 
    1) Decode message bytes to UTF-8 and parse as JSON.
    - On failure, it will log and send the raw text to the DLQ with reason decode error.
    2) Validate the JSON against NetworkEvent and build a JSON.
    - On ValidationError, it will log and send the parsed event to the DLQ with reason schema_validation_failed, then return.
    3) POST the cleaned payload to the Event Worker API (with internal retries/backoff).
    - On final failure, it will log and send the cleaned payload to the DLQ with reason.
    """
    async def process_message(event_msg, http_client, dlq_producer):
        try:
            raw_text = event_msg.value.decode("utf-8")
            parsed_event = json.loads(raw_text)
        except Exception as decode_error:
            raw_text_safe = event_msg.value.decode("utf-8", errors="replace")
            await send_to_dlq(dlq_producer, raw_text_safe, f"decode:{decode_error}")
            return

        try:
            event_model = NetworkEvent(**parsed_event)
            clean_payload = json.loads(event_model.model_dump_json())
        except ValidationError as schema_error:
            await send_to_dlq(dlq_producer, parsed_event, "schema_validation_failed")
            return

        try:
            await post_event(http_client, clean_payload)
            print(
                f"Posted to Event Worker API (in: partition={event_msg.partition}, "
                f"offset={event_msg.offset}, key={clean_payload.get('phone_number')})"
            )
        except Exception as final_post_error:
            published = await send_to_dlq(dlq_producer, clean_payload, f"post:{final_post_error}")
            if not published:
                print("No DLQ available or DLQ publish failed. Event may need manual recovery.")
        finally:
            print("-" * 60)


    async with httpx.AsyncClient(limits=httpx.Limits(max_keepalive_connections=0)) as http_client:
        print(f"HTTP client ready (EVENT_WORKER_API={EVENT_WORKER_API})\n")

        try:
            async for event_msg in consumer:
                await process_message(event_msg, http_client, dlq_producer)

        except asyncio.CancelledError:
            print("\nCancelled - shutting down.")

        finally:
            if dlq_producer:
                try:
                    await dlq_producer.stop()
                except Exception:
                    pass
            try:
                await consumer.stop()
            except Exception:
                pass
            print("Bye!")

if __name__ == "__main__":
    asyncio.run(run())
