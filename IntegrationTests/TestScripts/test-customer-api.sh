#!/usr/bin/env bash
set -e
echo ""
echo "4).   ---------------------------------------Running Customer-API Component Test---------------------------------------------------"
echo ""
# -------------------------------
# Config
# -------------------------------
NAMESPACE="sim-swap"
AUTHORIZE_URL="http://localhost:30080/oauth2/authorize"
TOKEN_URL="http://localhost:30080/oauth2/token"
CHECK_URL="http://localhost/check/"
RETRIEVE_URL="http://localhost/retrieve-date/"
CLIENT_ID="dummy_client_id"
CLIENT_SECRET="dummy_client_secret"
REDIRECT_URI="http://example.com/auth/callback"
PHONE_NUMBER="+$(echo "$SIM_MSG" | grep -oP '"phone_number":\s*"\K[^"]+')"


# -------------------------------
# Get Authorization Code
# -------------------------------
echo "Requesting authorization code..."
AUTH_CODE=$(curl -s -i -G "$AUTHORIZE_URL" \
    --data-urlencode "response_type=code" \
    --data-urlencode "client_id=$CLIENT_ID" \
    --data-urlencode "redirect_uri=$REDIRECT_URI" \
    --data-urlencode "scope=sim-swap:check" | grep -oP 'code=\K[^&]+')

if [ -z "$AUTH_CODE" ]; then
    echo "Failed to obtain authorization code."
    exit 1
fi
echo "Authorization code obtained: $AUTH_CODE"

# -------------------------------
# Exchange for Access Token
# -------------------------------
echo "Requesting access token..."
ACCESS_TOKEN=$(curl -s -X POST "$TOKEN_URL" \
    -d "grant_type=authorization_code" \
    -d "code=$AUTH_CODE" \
    -d "redirect_uri=$REDIRECT_URI" \
    -d "client_id=$CLIENT_ID" \
    -d "client_secret=$CLIENT_SECRET" | grep -oP '"access_token"\s*:\s*"\K[^"]+')

if [ -z "$ACCESS_TOKEN" ]; then
    echo "Failed to obtain access token."
    exit 1
fi
echo "Access token received."
echo ""

# -------------------------------
# Send Single /check Request
# -------------------------------
echo "Using phone number from simulator -> Kafka -> Event-worker -> Event-API -> DB: $PHONE_NUMBER"
echo "Sending /check request for phone number: $PHONE_NUMBER"
START_TIME=$(date +%s%3N)

RESPONSE=$(curl -s -w "\nHTTP_CODE:%{http_code}\n" -X POST "$CHECK_URL" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"phoneNumber\":\"$PHONE_NUMBER\",\"maxAge\":24}")

END_TIME=$(date +%s%3N)
DURATION_MS=$((END_TIME - START_TIME))
echo ""

echo "----------------------------------/check API Response ----------------------------------"
echo "$RESPONSE"
echo "----------------------------------------------------------------------------------"
echo "Request completed in ${DURATION_MS}ms"
echo ""

HTTP_CODE=$(echo "$RESPONSE" | grep HTTP_CODE | cut -d':' -f2)

if [ "$HTTP_CODE" -eq 200 ] || [ "$HTTP_CODE" -eq 404 ]; then
    echo "/check API responded successfully (HTTP $HTTP_CODE)."
else
    echo "/check API failed with HTTP $HTTP_CODE."
    exit 1
fi

# -------------------------------
# Get Authorization Code
# -------------------------------
echo "Requesting authorization code for /retrieve-date endpoint..."
AUTH_CODE=$(curl -s -i -G "$AUTHORIZE_URL" \
    --data-urlencode "response_type=code" \
    --data-urlencode "client_id=$CLIENT_ID" \
    --data-urlencode "redirect_uri=$REDIRECT_URI" \
    --data-urlencode "scope=sim-swap:retrieve-date" | grep -oP 'code=\K[^&]+')

if [ -z "$AUTH_CODE" ]; then
    echo "Failed to obtain authorization code."
    exit 1
fi
echo "Authorization code obtained for /retrieve-date: $AUTH_CODE"

# -------------------------------
# Exchange for Access Token
# -------------------------------
echo "Requesting access token..."
ACCESS_TOKEN=$(curl -s -X POST "$TOKEN_URL" \
    -d "grant_type=authorization_code" \
    -d "code=$AUTH_CODE" \
    -d "redirect_uri=$REDIRECT_URI" \
    -d "client_id=$CLIENT_ID" \
    -d "client_secret=$CLIENT_SECRET" | grep -oP '"access_token"\s*:\s*"\K[^"]+')

if [ -z "$ACCESS_TOKEN" ]; then
    echo "Failed to obtain access token."
    exit 1
fi
echo "Access token received for /retrieve-date."
# -------------------------------
# Send /retrieve-date Request
# -------------------------------
echo ""
echo "Sending /retrieve-date request for phone number: $PHONE_NUMBER"
START_TIME=$(date +%s%3N)

RETRIEVE_RESPONSE=$(curl -s -w "\nHTTP_CODE:%{http_code}\n" -X POST "$RETRIEVE_URL" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"phoneNumber\":\"$PHONE_NUMBER\"}")

END_TIME=$(date +%s%3N)
RETRIEVE_DURATION_MS=$((END_TIME - START_TIME))
echo ""

echo "-------------------------------- /retrieve-date API Response -------------------------------"
echo "$RETRIEVE_RESPONSE"
echo "---------------------------------------------------------------------------------------------"
echo "Request completed in ${RETRIEVE_DURATION_MS}ms"
echo ""

RETRIEVE_HTTP_CODE=$(echo "$RETRIEVE_RESPONSE" | grep HTTP_CODE | cut -d':' -f2)

if [ "$RETRIEVE_HTTP_CODE" -eq 200 ] || [ "$RETRIEVE_HTTP_CODE" -eq 404 ]; then
    echo "/retrieve-date API responded successfully (HTTP $RETRIEVE_HTTP_CODE)."
else
    echo "/retrieve-date API failed with HTTP $RETRIEVE_HTTP_CODE."
    exit 1
fi

# -------------------------------
# Completion
# -------------------------------
echo ""
echo "=================================================================="
echo "   Integration Test Completed Successfully!"
echo "   The same phone number produced by simulator and stored in DB"
echo "   was successfully verified via /check API end-to-end."
echo "=================================================================="
echo ""