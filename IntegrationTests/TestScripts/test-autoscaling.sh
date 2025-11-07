#!/usr/bin/env bash
set -e

echo "1). ---------------------------------------Running Event-Worker Scaling Test----------------------------------------------"

# ---- Wait for KEDA to scale ----
sleep 100

replicas=$(kubectl get deploy event-worker -n sim-swap -o jsonpath='{.status.replicas}')
echo "Current replicas: $replicas"

if [ -z "$replicas" ] || [ "$replicas" -le 1 ]; then
    echo "Autoscaling Event-Worker test FAILED"
    kill $SIM_PID 2>/dev/null || true
    exit 1
fi
# ------------Cleanup------------
echo "Stopping event simulator..."
kill $SIM_PID 2>/dev/null || true
wait $SIM_PID 2>/dev/null || true
echo "Event simulator stopped."
echo "--------------------------------------------Autoscaling Event-Worker test PASSED!----------------------------------------"
echo ""
