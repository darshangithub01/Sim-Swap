#!/bin/bash
# =======================================================
# Verify Event API → Database Integration
# =======================================================
# Extract phone_number from event worker logs

echo "3).   ---------------------------------------Running Event API to Database Integration Test-----------------------------------"
TEST_KEY="+$(echo "$SIM_MSG" | grep -oP '"phone_number":\s*"\K[^"]+')"


echo "Extracted phone_number: $TEST_KEY from Event worker logs."
echo "Checking if this record exists in the 'sim_events' table..."

# -------------------------------------------------------
# Get the Postgres pod name dynamically
# -------------------------------------------------------
DB_POD=$(kubectl get pods -n sim-swap -l app=postgres -o jsonpath='{.items[0].metadata.name}')

# -------------------------------------------------------
# Query the database for the specific phone_number
# -------------------------------------------------------
DB_RESULT=$(kubectl exec -n sim-swap "$DB_POD" -- \
    psql -U postgres -d SIM_SWAP -t -A -c \
    "SELECT phone_number FROM sim_events WHERE phone_number='$TEST_KEY' LIMIT 1;" 2>/dev/null)

# -------------------------------------------------------
# Verification and Output
# -------------------------------------------------------
if [[ "$DB_RESULT" == "$TEST_KEY" ]]; then
    echo "Event Worker and Event API are working correctly."
    echo "phone_number=$TEST_KEY successfully stored in the database."
    echo ""
    echo "Full record details:"
    kubectl exec -n sim-swap "$DB_POD" -- \
        psql -U postgres -d SIM_SWAP -c \
        "SELECT * FROM sim_events WHERE phone_number='$TEST_KEY' LIMIT 1;"
else
    echo "Record not found for phone_number=$TEST_KEY."
fi

echo ""
echo "----------------------------Event API to Database Integration Test Completed!---------------------------------"
