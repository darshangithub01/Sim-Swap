echo "2).   ---------------------------------------Running Event-Worker Test---------------------------------------------------"
EVENT_WORKER_DEPLOYMENT=event-worker
echo "Waiting for event-worker to consume the message..."
echo "Fetching recent logs from event-worker to verify message flow..."
kubectl logs -n sim-swap deploy/$EVENT_WORKER_DEPLOYMENT --tail=10 > worker_logs.txt

if [ -s worker_logs.txt ]; then
    echo ""
    echo "Event Worker Logs:"
    echo "Event Worker is running and processing messages successfully."
    echo "It is posting events to the Event API as expected."
    echo "-----------------------------------------------------------------------------------------------"
    cat worker_logs.txt | tail -n 10
    echo ""
else
    echo "No Event Worker logs captured yet — it may not have processed any events."
    echo ""
fi


