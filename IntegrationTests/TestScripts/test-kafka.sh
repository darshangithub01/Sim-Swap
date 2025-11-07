#!/usr/bin/env bash
set -e
echo "1).   ---------------------------------------Running Kafka Component Test---------------------------------------------------"

# ---- Kafka Pod readiness check ----
KAFKA_POD=$(kubectl get pods -n sim-swap -l app=kafka -o jsonpath='{.items[0].metadata.name}')

if [ -z "$KAFKA_POD" ]; then
    echo "Kafka pod not found! Deployment failed."
    exit 1
fi

echo "Waiting for Kafka pod '$KAFKA_POD' to be ready..."
kubectl wait --for=condition=ready pod "$KAFKA_POD" -n sim-swap --timeout=120s

echo "Kafka pod '$KAFKA_POD' is running and ready!"

# ---- Create a test topic ----
TEST_TOPIC="test-topic"
kubectl exec -n sim-swap "$KAFKA_POD" -- kafka-topics.sh \
    --create --topic "$TEST_TOPIC" --bootstrap-server localhost:9092 --replication-factor 1 --partitions 1 || true

echo "Test topic '$TEST_TOPIC' is ready."

# ---- Produce and consume a manual test message ----
TEST_MSG="HelloKafka"
kubectl exec -n sim-swap "$KAFKA_POD" -- bash -c "echo '$TEST_MSG' | kafka-console-producer.sh --broker-list localhost:9092 --topic $TEST_TOPIC"

MSG=$(kubectl exec -n sim-swap "$KAFKA_POD" -- kafka-console-consumer.sh \
    --bootstrap-server localhost:9092 --topic "$TEST_TOPIC" --from-beginning --timeout-ms 5000 --max-messages 1)

if [ "$MSG" == "$TEST_MSG" ]; then
    echo "Manual Kafka test PASSED! Message: $MSG"
else
    echo "Manual Kafka test FAILED!"
    exit 1
fi
echo "Kafka Simulator to Kafka Test Begins..."
# Verify Simulator to Kafka ----
SIM_TOPIC="network-events"   
SIM_MSG=$(kubectl exec -n sim-swap "$KAFKA_POD" -- kafka-console-consumer.sh \
    --bootstrap-server localhost:9092 --topic "$SIM_TOPIC" --from-beginning --timeout-ms 5000 --max-messages 1)

if [ -n "$SIM_MSG" ]; then
    echo "Simulator to Kafka test PASSED!" 
    echo "Received message: $SIM_MSG"
else
    echo "Simulator to Kafka test FAILED! No message received."
    exit 1
fi
export SIM_MSG
echo ""
echo "----------------------------Kafka Integration Test Completed Successfully!---------------------------------"
echo ""