#!/bin/bash
export XDG_RUNTIME_DIR=/run/user/1000
export DBUS_SESSION_BUS_ADDRESS=unix:path=${XDG_RUNTIME_DIR}/bus
export PULSE_SERVER=unix:${XDG_RUNTIME_DIR}/pulse/native
export DISPLAY=:0

cd /home/ramon/REMI_CORE
pkill -f "uvicorn main:app"
nohup /usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 5000 > uvicorn.log 2>&1 &
echo "[*] Servidor FastAPI y canal de audio de Vega iniciados correctamente."
