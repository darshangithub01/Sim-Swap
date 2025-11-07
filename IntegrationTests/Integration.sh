#!/usr/bin/env bash
set -e

# ---- Setup K8s environment ----
source ./env-setup.sh


# ---- Run all test cases ----
# 1) Autoscaling tests
echo "---------------------------------------------------AutoScaling Tests-----------------------------------------------------"
echo ""
# ---- Start simulator ----
source ./simulator.sh
source ./TestScripts/test-autoscaling.sh
# 2) Service tests
echo "----------------------------------------------------Service Tests----------------------------------------------------------"
echo ""
source ./TestScripts/test-kafka.sh
source ./TestScripts/test-event-worker.sh
source ./TestScripts/test-event-api.sh
source ./TestScripts/test-customer-api.sh

# ---- Cleanup ----
echo ""
echo "Cleaning up..."
kubectl delete all,pvc,configmap,secret --all -n sim-swap
echo ""
echo "All tests completed successfully!"
