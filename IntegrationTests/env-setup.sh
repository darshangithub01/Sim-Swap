#!/usr/bin/env bash
set -e

echo "===== Deploying Kubernetes Resources ====="
if [ -f "../k8s/deploy.py" ]; then
    (cd ../ && python k8s/deploy.py)
else
    kubectl apply -f ../k8s/01-namespace
    kubectl apply -f ../k8s/02-secrets
    kubectl apply -f ../k8s/03-pvc
    kubectl apply -f ../k8s/04-configmap
    kubectl apply -f ../k8s/05-rbac
    kubectl apply -f ../k8s/06-database
    kubectl apply -f ../k8s/07-kafka
    kubectl apply -f ../k8s/08-service
    kubectl apply -f ../k8s/09-apps
    kubectl apply -f ../k8s/10-scaledobjects
    kubectl apply -f ../k8s/11-prometheus
fi

echo "Waiting for application pods to become ready..."
kubectl wait --for=condition=available deployment/event-worker -n sim-swap --timeout=180s
echo "Kubernetes environment ready!"
