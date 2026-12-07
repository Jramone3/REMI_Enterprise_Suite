#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="/home/ramon/REMI_CORE/repos/REMI_IA_Core"
MODELFILE="/home/ramon/REMI_CORE/Modelfile.remi"
LOG_FILE="/tmp/remi_server.log"

if ! pgrep -f "ollama serve" >/dev/null 2>&1; then
    nohup ollama serve >/tmp/ollama_serve.log 2>&1 &
    sleep 2
fi

for i in $(seq 1 15); do
    if curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
        break
    fi
    sleep 1
done

if [ -f "$MODELFILE" ]; then
    ollama create remi:3b -f "$MODELFILE" >/dev/null 2>&1 || true
fi

curl -sf http://127.0.0.1:11434/api/generate \
    -d '{"model":"remi:3b","prompt":"ok","stream":false,"keep_alive":"10m","options":{"num_ctx":1024,"num_predict":16,"num_thread":2}}' >/dev/null 2>&1 || true

pkill -f "uvicorn server:app" >/dev/null 2>&1 || true
sleep 1

cd "$REPO_DIR"
nohup python3 -m uvicorn server:app --host 127.0.0.1 --port 5000 >"$LOG_FILE" 2>&1 &
sleep 2
tail -n 10 "$LOG_FILE"
