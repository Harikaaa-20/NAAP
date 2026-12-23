#!/bin/bash
# ========================================================
# Network Automation Platform - Startup Script (Linux/macOS)
# ========================================================

set -e

echo "=========================================================="
echo "   Starting Network Automation Platform                   "
echo "=========================================================="

if ! command -v docker &> /dev/null; then
    echo "[ERROR] Docker is not installed or not in PATH."
    exit 1
fi

if [ ! -f .env ]; then
    echo "[INFO] Creating .env from .env.example..."
    cp .env.example .env
fi

echo "[STEP 1/3] Building and starting Docker services..."
docker compose up --build -d

echo "[STEP 2/3] Waiting for services to become healthy..."
sleep 8

docker compose ps

echo ""
echo "[STEP 3/3] Network Automation Platform is ONLINE!"
echo "----------------------------------------------------------"
echo " Dashboard URL:         http://localhost:5000"
echo " FastAPI Controller:    http://localhost:8000"
echo " FastAPI Swagger Docs:  http://localhost:8000/docs"
echo " Router SSH:            localhost:22 (or 2222)"
echo " Switch HTTPS:          https://localhost:443 (or 8443)"
echo "----------------------------------------------------------"

if command -v open &> /dev/null; then
    open "http://localhost:5000"
elif command -v xdg-open &> /dev/null; then
    xdg-open "http://localhost:5000"
fi

