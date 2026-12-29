#!/bin/bash
# Keeps CareerPilot running on port 18142: checks every 60s and restarts it if it is down.
exec 9>/tmp/careerpilot_keepalive.lock
flock -n 9 || exit 0
cd ~/CareerPilot
while true; do
  if ! curl -s -m 5 http://127.0.0.1:18142/_stcore/health | grep -q ok; then
    echo "$(date) starting CareerPilot" >> keepalive.log
    pkill -f "streamlit run app.py --server.port 18142" 2>/dev/null
    nohup /opt/tljh/user/bin/python3 -m streamlit run app.py --server.port 18142 --server.address 0.0.0.0 --server.headless true --server.enableCORS false --server.enableXsrfProtection false --browser.gatherUsageStats false --server.fileWatcherType none > streamlit.log 2>&1 &
    sleep 40
  fi
  sleep 60
done
