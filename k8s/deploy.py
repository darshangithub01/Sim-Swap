import subprocess
import sys
import time

commands = [
    "docker build --no-cache -t event-service-worker:latest ./event-service-worker",
    "docker build --no-cache -t event-service-api:latest ./event-service-api",
    "docker build --no-cache -t my-postgres:latest ./database-service", 
    "docker build --no-cache -t auth_service:latest ./auth_service",
    "docker build --no-cache -t customer-api:latest ./customer-api",
    "helm repo add kedacore https://kedacore.github.io/charts",
    "helm repo update",
    "helm install keda kedacore/keda --namespace sim-swap --create-namespace",
    "kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/baremetal/deploy.yaml",
    "kubectl apply -f ./k8s/01-namespace",
    "kubectl apply -f ./k8s/02-secrets",
    "kubectl apply -f ./k8s/03-pvc",
    "kubectl apply -f ./k8s/04-configmaps",
    "kubectl apply -f ./k8s/05-rbac",
    "kubectl apply -f ./k8s/06-databases",
    "kubectl apply -f ./k8s/07-kafka",
    "kubectl apply -f ./k8s/08-services",
    "kubectl apply -f ./k8s/09-apps",
    "kubectl apply -f ./k8s/10-scaledobjects",
    "kubectl apply -f ./k8s/11-prometheus",
]

def wait_for_ingress_controller(timeout=300):
    print("\nWaiting for ingress-nginx controller to be ready...")
    start = time.time()
    while time.time() - start < timeout:
        result = subprocess.run(
            "kubectl get pods -n ingress-nginx -l app.kubernetes.io/component=controller "
            "-o jsonpath='{.items[0].status.phase}'",
            shell=True,
            capture_output=True,
            text=True
        )
        if "Running" in result.stdout:
            print("Ingress NGINX Controller is running!")
            return True
        time.sleep(5)
    print("Timeout: Ingress controller not ready after waiting.")
    sys.exit(1)

def run(cmd):
    print(f"\nRunning: {cmd}")
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print(f"Command failed: {cmd}")
        sys.exit(result.returncode)

for c in commands:
    if "kubectl apply -f ./k8s/08-services" in c:
        wait_for_ingress_controller()
    run(c)

port_forward_cmd = "kubectl port-forward -n ingress-nginx svc/ingress-nginx-controller 80:80"
subprocess.Popen(port_forward_cmd, shell=True)

print("\nDeployment completed successfully!")
