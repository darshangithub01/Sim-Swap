#!/usr/bin/env bash
set -e

SIM_DIR="../event-simulator"
echo "Setting up and running event simulator..."

cd "$SIM_DIR" || { echo "Simulator folder not found!"; exit 1; }

# ---- Setup virtual environment ----
if [ ! -d "venv" ]; then
    python -m venv venv
fi

# Activate venv (Linux/Mac or Windows Git Bash)
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate
pip install -r requirements.txt

# ---- Run simulator in background ----
echo "Starting simulator in background..."
python simulator.py sim_event_seed_data.csv 150 &
SIM_PID=$!

# Return to project root
cd -

# Export PID so other scripts can access it
export SIM_PID
echo "Simulator started with PID $SIM_PID"
