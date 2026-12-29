#!/bin/bash
# Start CareerPilot on the class server (crait10) on the port the App page assigned.
# Usage:  bash start_server.sh 49xxx
PORT="${1:?Give the port from the App page, e.g. bash start_server.sh 49200}"
cd "$(dirname "$0")"
nohup python3 -m streamlit run app.py --server.port "$PORT" --server.address 0.0.0.0 \
  --server.headless true --server.enableCORS false --server.enableXsrfProtection false \
  --browser.gatherUsageStats false --server.fileWatcherType none > streamlit.log 2>&1 < /dev/null &
echo "CareerPilot starting on port $PORT (log: streamlit.log)"
