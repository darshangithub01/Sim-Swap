# Authorization Service

This is a simple authorization service that verifies user credentials and issues JWT tokens for authenticated users.

## Setup

### Environment

Set up a new virtual environment and activate it:

```bash
python -m venv venv
# source venv/bin/activate  # On Linux/MacOS
# or
# venv\Scripts\activate  # On Windows
```

The service requires the following environment variables to be set:

- `CLIENT_ID`: The client ID for the OAuth2 provider
- `CLIENT_SECRET`: The client secret for the OAuth2 provider
- `REDIRECT_URI`: The redirect URI for the OAuth2 provider
- `ALLOWED_SCOPES`: Space-separated list of allowed scopes

You can set these variables in a `.env` file in the root of the project as per the `.env.example` file.

### Generating Keys

Generate RSA keys for signing and verifying JWT tokens:

```bash
# In auth_service directory
openssl genrsa -out private_key.pem 2048
openssl rsa -in private_key.pem -pubout -out public_key.pub
```

### Dependencies

Use the `requirements.txt` file to install the necessary dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Running the Service

To run the authorization service, use the following command:

```bash
# In auth_service directory
uvicorn app.main:app
```

The service will be available at `http://localhost:8000`.

### Endpoints

**1. `GET /oauth2/authorize`:**

- Redirects the user to the OAuth2 provider's authorization page.
- Query Parameters:
  - `response_type` (*required*): Should be set to `code`.
  - `client_id` (*required*): The client ID.
  - `redirect_uri` (*required*): The redirect URI.
  - `scope` (*required*): The scope of the access request.
  - `state` (*optional*): Optional value to maintain state between the request and callback.
- Example:

    ```http
    GET /oauth2/authorize?response_type=code&client_id=your_client_id&redirect_uri=http://localhost:8000/oauth2/callback&scope=read&state=123
    ```

**2. `POST /oauth2/token`:**

- Exchanges an authorization code for an access token.
- Request Body (application/x-www-form-urlencoded):
  - `grant_type` (*required*): Should be set to `authorization_code`.
  - `code` (*required*): The authorization code received from the authorization endpoint.
  - `redirect_uri` (*required*): The redirect URI.
  - `client_id` (*required*): The client ID.
  - `client_secret` (*required*): The client secret.
- Example:

  ```http
  POST /oauth2/token
  Content-Type: application/x-www-form-urlencoded
  grant_type=authorization_code&code=auth_code&redirect_uri=http://localhost:8000/oauth2/callback&client_id=your_client_id&client_secret=your_client_secret
  ```

- Response:

  ```json
  {
    "access_token": "your_access_token",
    "token_type": "Bearer",
    "expires_in": 3600,
  }
  ```

**3. `GET /.well-known/jwks.json`:**

- Returns the JSON Web Key Set (JWKS) for verifying JWT tokens.
- Example:

  ```http
  GET /.well-known/jwks.json
  ```

- Response:

  ```json
  {
    "keys": [
      {
        "kty": "RSA",
        "kid": "your_key_id",
        "use": "sig",
        "alg": "RS256",
        "n": "modulus",
        "e": "exponent"
      }
    ]
  }
  ```

## Run with Docker

You can also run the service using Docker. First, build the Docker image:

```bash
docker build -t auth_service .
```

Then run the container:

```bash
docker run -p 9000:9000 \
 -e CLIENT_ID=<your_client_id> \
 -e CLIENT_SECRET=<your_client_secret> \
 -e REDIRECT_URI=http://example.com/auth/callback \
 -e ALLOWED_SCOPES="sim-swap:check sim-swap:retrieve-date" \
 auth_service
```

The service will be available at `http://localhost:9000`.
Make sure to replace `<your_client_id>` and `<your_client_secret>` with your actual credentials.

## Testing

You can run the test suite by running pytest in the root directory (auth_service):

```bash
pytest

# For coverage report
pytest --cov=app --cov-report=term-missing
```
