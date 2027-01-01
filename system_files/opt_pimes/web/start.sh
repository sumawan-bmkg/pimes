#!/bin/bash
# PIMES Information System - Startup Script
# Add to crontab: @reboot /opt/pimes/web/start.sh

export PYTHONUNBUFFERED=1

# Wait for PostgreSQL
sleep 10

# Kill any existing instance on port 8100
lsof -ti:8100 | xargs kill -9 2>/dev/null
sleep 2

# Start the Information System
cd /opt/pimes/web
nohup /opt/pimes/laws/runtime/.venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8100 > web.log 2>&1 &

echo "PIMES Information System started on port 8100 at $(date)"
