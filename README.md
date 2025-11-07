# Telstra SIM-Swap Project (ID: P000338SE)

## Team

- Fenil Rangani (S4068391)
- Christina Babu (S4070338)
- Darshan Nandish (S4067322)
- Prajwal Gujjugoli Manjunath (S4062507)
- Vidyut Venkatesan (S3925040)

**Product Owner**: Paul Atkins  
**Project Supervisor**: Amir Homayoon Ashrafzadeh

## Release Notes

### Release 1.0.0 - October 2025

- Initial release of the SIM Swap Detection System.
- Includes complete microservices setup:
  - customer-api: Camara-compliant REST API for SIM swap status checks (/check and /retrieve-date).
  - auth_service: OAuth2 / JWT-based authentication and token validation service.
  - event-simulator: Generates network event data (approx 50 transactions/second).
  - event-service-worker: Kafka consumer that processes and classifies events.
  - event-service-api: Persists processed events to PostgreSQL and exposes retrieval endpoints.
- End-to-end deployment on Kubernetes using Docker Desktop.
- Achieves sub-100 ms detection and API response time in testing.

## Installation & Running Instructions

This section will provide instructions on how to set up and run the SIM Swap Project on local Kubernetes cluster. To run the services locally without Kubernetes, please refer to the individual microservice README files.

For more detailed instructions, please read the Development Guide.

### Prerequisites

- **Operating System**: Linux or Windows with WSL 2
- **Core Tools**:
  - **Python**: 3.13+ with pip 25.1.1+
  - **Docker**: Docker Desktop v4.43.2+ / Docker Engine v28.3.2+ (with Kubernetes v1.32.2+)
  - **kubectl**: v1.34.1+
  - **Helm**: v3.19.0+
  - **Git**: Latest version

### 1. Clone the Repository

```bash
git clone https://github.com/Vidyut03/Sim-Swap-Project.git
cd Sim-Swap-Project
```

### 2. Set Up Kubernetes Cluster

Open Docker Desktop -> Settings -> Kubernetes -> Enable Kubernetes, then click Create/Reset Cluster.

### 3. Deploy the Services

```bash
python3 k8s/deploy.py
```

This script builds all service images, creates a Kubernetes namespace, and deploys every microservice.

After deployment, view the status of pods:

```bash
kubectl get pods -n sim-swap
```

### 4. Access the Services

Once deployed, you can access the services in the following host ports:

| Service                 | Host                |
|-------------------------|---------------------|
| customer-api            | localhost:80        |
| auth_service            | localhost:9000      |

The Event Simulator and Event Service Worker run as background services within the cluster. These will automatically process and add the events sent by the Event Simulator to the database.

### 5. Testing the Setup

First, run the event simulator to start generating events:

```bash
cd event-simulator
```

Add a .env file with the following content:

```bash
KAFKA_BROKER=localhost:30092
KAFKA_TOPIC=network-events
```

Then, run the simulator:

```bash
python3 event_simulator.py sim_event_seed_data.csv 50
```

This will start sending network events from `sim_event_seed_data.csv` to the Kafka topic at a rate of 50 events per second.

Then, obtain an access token from the auth_service using the default credentials provided below. Then, use this token to access the customer-api endpoints.

First, make a GET request to the /oauth2/authorize endpoint to initiate the OAuth2 flow:

```bash
curl "http://localhost:9000/oauth2/authorize?response_type=code&client_id=dummy_client_id&redirect_uri=http://example.com/auth/callback&scope=sim-swap:check%20sim-swap:retrieve-date&state=xyz"
```

Visit the URL in your browser and you will be redirected to the specified redirect URI with an authorization code.

Next, exchange the authorization code for an access token by making a POST request to the /oauth/token endpoint:


```bash
curl -X POST http://localhost:9000/oauth/token \
 -H "Content-Type: application/x-www-form-urlencoded" \
 -d "grant_type=authorization_code&client_id=dummy_client_id&client_secret=dummy_client_secret&code=<AUTHORIZATION_CODE>&redirect_uri=http://example.com/auth/callback"
```

Replace `<AUTHORIZATION_CODE>` with the code received in the previous step.

You will receive a JSON response containing the access token.

Use this token to access the customer-api endpoints by including it in the Authorization header:

```bash
# /check endpoint
curl -X POST http://localhost:80/check \
 -H "Authorization: Bearer <ACCESS_TOKEN>" \
 -d '{
    "phone_number": "<phone_number>",
    "maxAge": <max_age_to_check_in_hours>
 }'
```

This will return the SIM swap status for the provided phone number with the specified maximum age.

```bash
# /retrieve-date endpoint
curl -X POST http://localhost:80/retrieve-date \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "phone_number": "<phone_number>"
 }'
```

This will return the latest SIM swap date for the provided phone number.

## Change Log

| Version | Date       | Description
|---------|------------|---------------------------------------------------------
| 1.0.0  | Oct 2025  | Initial stable release with all five microservices, Kubernetes deployment scripts, and full Camara API compliance.

## Project URLs

- GitHub Repository:
<https://github.com/Vidyut03/Sim-Swap-Project>

## Credentials

Default Auth Server Credentials for Deployment:

    - Client ID: `dummy_client_id`
    - Client Secret: `dummy_client_secret`
    - Redirect URI: `http://example.com/auth/callback`
    - Allowed Scopes: `sim-swap:check`, `sim-swap:retrieve-date`

You can use the above credentials to obtain OAuth2 tokens for accessing the customer-api endpoints. To change the credentials, modify the `k8s/09-apps/auth_service-deployment.yaml` file before deployment.  
These credentials do not apply to local runs of the microservices. They are only for the Kubernetes deployment.
