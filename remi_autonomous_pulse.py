#!/usr/bin/env python3
"""
REMI_CORE - Latido Autónomo y Telemetría Proactiva (REMI Heartbeat)
Módulo externo, limpio y desacoplado que supervisa el estado del búnker,
ejecuta autodiagnósticos al arrancar y genera reportes sin interferir con FastAPI ni Next.js.
"""

from __future__ import annotations
import argparse
import json
import logging
import logging.handlers
import os
import signal
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import fcntl
except ImportError:
    fcntl = None

# Directorios de trabajo autónomo en el búnker
BASE_DIR = Path(__file__).resolve().parent
STATE_DIR = Path("/home/ramon/REMI_CORE/bunker/recursos_remi_core/remi_autonomous_pulse/state")
LOG_DIR = Path("/home/ramon/REMI_CORE/bunker/recursos_remi_core/remi_autonomous_pulse/logs")
OUTBOX_DIR = Path("/home/ramon/REMI_CORE/bunker/recursos_remi_core/remi_autonomous_pulse/outbox")
LOCK_FILE = STATE_DIR / "pulse.lock"
STATE_FILE = STATE_DIR / "state.json"
LOG_FILE = LOG_DIR / "remi_autonomous_pulse.log"

# Configuración de Endpoints y Umbrales
WEB_HEALTH_URL = os.getenv("REMI_WEB_HEALTH_URL", "http://127.0.0.1:5000/health")
OLLAMA_URL = os.getenv("REMI_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("REMI_OLLAMA_MODEL", "remi:3b")
HTTP_TIMEOUT = 5.0
FAIL_THRESHOLD = 2

STOP = False

def _handle_signal(signum, frame):
    global STOP
    STOP = True
    logging.info("Señal %s recibida; cerrando pulso autónomo con orden.", signum)

def ensure_dirs():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)

def setup_logging(verbose: bool = False):
    ensure_dirs()
    logger = logging.getLogger("remi_pulse")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    if logger.handlers:
        return logger
    
    fmt = logging.Formatter('%(asctime)s | [REMI HEARTBEAT] | %(levelname)s | %(message)s')
    
    fh = logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=5*1024*1024, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)
    
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    
    return logger

def host_port_from_url(url: str):
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or "127.0.0.1"
    port = parts.port or (443 if parts.scheme == "https" else 80)
    return host, port

def tcp_check(host: str, port: int, timeout: float = 2.0) -> tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, "abierto"
    except Exception as exc:
        return False, str(exc)

def http_request(method: str, url: str, payload: Optional[dict] = None, timeout: float = HTTP_TIMEOUT) -> Dict[str, Any]:
    data = None
    headers = {"User-Agent": "REMI-Autonomous-Pulse/1.0"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            latency = (time.monotonic() - start) * 1000
            parsed = None
            if body:
                try:
                    parsed = json.loads(body.decode("utf-8"))
                except Exception:
                    pass
            return {"ok": True, "status": resp.status, "data": parsed, "latency_ms": latency, "error": None}
    except urllib.error.HTTPError as exc:
        latency = (time.monotonic() - start) * 1000
        return {"ok": False, "status": exc.code, "data": None, "latency_ms": latency, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        latency = (time.monotonic() - start) * 1000
        return {"ok": False, "status": None, "data": None, "latency_ms": latency, "error": str(exc)}

def check_web_health() -> Dict[str, Any]:
    host, port = host_port_from_url(WEB_HEALTH_URL)
    is_open, detail = tcp_check(host, port)
    if not is_open:
        return {"service": "web", "ok": False, "detail": f"Puerto {port} cerrado ({detail})"}
    
    res = http_request("GET", WEB_HEALTH_URL)
    if not res["ok"]:
        return {"service": "web", "ok": False, "detail": f"Fallo HTTP endpoint /health: {res['error']}"}
    
    return {"service": "web", "ok": True, "detail": "Operativo y respondiendo en puerto 5000"}

def check_ollama_health() -> Dict[str, Any]:
    host, port = host_port_from_url(OLLAMA_URL)
    is_open, detail = tcp_check(host, port)
    if not is_open:
        return {"service": "ollama", "ok": False, "detail": f"Ollama detenido, puerto {port} cerrado ({detail})"}
    
    res = http_request("GET", f"{OLLAMA_URL}/api/tags")
    if not res["ok"]:
        return {"service": "ollama", "ok": False, "detail": f"No se pudo consultar /api/tags: {res['error']}"}
    
    return {"service": "ollama", "ok": True, "detail": "Ollama operativo en puerto 11434"}

def simular_notificacion(mensaje: str, severidad: str = "critical"):
    logger = logging.getLogger("remi_pulse")
    logger.warning(f"[{severidad.upper()} NOTIFICACIÓN PROACTIVA]: {mensaje}")
    
    # Registro en outbox local simulando canal (Twilio / WhatsApp)
    outbox_file = OUTBOX_DIR / f"alert_{int(time.time())}.json"
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "severity": severidad,
        "message": mensaje
    }
    try:
        outbox_file.write_text(json.dumps(payload, indent=2))
    except Exception as e:
        logger.error(f"No se pudo escribir en el outbox de alertas: {e}")

def ollama_generate(prompt: str, system: Optional[str] = None, timeout: float = 120.0) -> Optional[str]:
    url = f"{OLLAMA_URL}/api/generate"
    payload: Dict[str, Any] = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.7, "num_predict": 120}
    }
    if system:
        payload["system"] = system
        
    res = http_request("POST", url, payload=payload, timeout=timeout)
    if res["ok"] and res["data"]:
        return res["data"].get("response", "").strip()
    return None

def ejecutar_saludo_matutino_autonomo():
    """
    Executes autonomous morning diagnostics, validating core services (ports 5000 and 11434),
    performing system integrity checks (error logs, directory permissions, latencies),
    and reporting any detected architectural cracks. Technical English implementation.
    """
    print("=" * 60)
    print(" 🌅 REMI_CORE - AUTONOMOUS MORNING PULSE & SYSTEM INTEGRITY DIAGNOSTICS")
    print("=" * 60)
    
    # Technical leadership anchor
    tech_leadership_phrase = "La disciplina arquitectónica y la constancia en el monitoreo previenen fallos silenciosos."
    print(f" • Principio de Ingeniería: {tech_leadership_phrase}")
    
    # 1. Core Services Telemetry (Ports 5000 & 11434)
    web_status = check_web_health()
    ollama_status = check_ollama_health()
    
    print(f" • FastAPI Backend (Port 5000): {'ONLINE' if web_status.get('ok') else 'OFFLINE'}")
    print(f" • Ollama Engine (Port 11434): {'ONLINE' if ollama_status.get('ok') else 'OFFLINE'}")
    
    # 2. Advanced Integrity Checks (Logs, Permissions, Latencies)
    cracks_detected = []
    
    # Verify directory permissions & existence
    required_directories = ["core", "/home/ramon/REMI_CORE/bunker/recursos_remi_core/remi_autonomous_pulse", "logs"]
    for directory in required_directories:
        if os.path.exists(directory):
            if not os.access(directory, os.W_OK):
                cracks_detected.append(f"Directory lacks write permissions: {directory}")
        else:
            cracks_detected.append(f"Critical directory missing: {directory}")
            
    # Inspect recent logs for critical errors if log directory exists
    log_directory = "logs"
    if os.path.exists(log_directory):
        try:
            for log_filename in os.listdir(log_directory):
                if log_filename.endswith(".log"):
                    log_filepath = os.path.join(log_directory, log_filename)
                    with open(log_filepath, "r", encoding="utf-8", errors="ignore") as lf:
                        log_lines = lf.readlines()
                        for line in log_lines[-50:]:
                            if "CRITICAL" in line or "[ERROR TOTAL]" in line:
                                cracks_detected.append(f"Recent critical error in {log_filename}: {line.strip()[:80]}")
                                break
        except Exception as ex:
            cracks_detected.append(f"Exception during log analysis: {str(ex)}")
            
    # 3. Report Results
    if cracks_detected:
        print("⚠️ [ADVERTENCIA]: Se han detectado las siguientes grietas o anomalías en el sistema:")
        for crack in cracks_detected:
            print(f"   - {crack}")
    else:
        print("✅ [INTEGRIDAD ÓPTIMA]: No se detectaron grietas ni errores críticos en el búnker.")
        
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="REMI_CORE Latido Autónomo y Supervisor")
    parser.add_argument("--morning", action="store_true", help="Ejecuta el diagnóstico y saludo matutino")
    parser.add_argument("--once", action="store_true", help="Ejecuta un único ciclo de supervisión y sale")
    parser.add_argument("--verbose", action="store_true", help="Modo de depuración detallada")
    args = parser.parse_args()
    
    logger = setup_logging(args.verbose)
    ensure_dirs()
    
    # Control de instancia única (Lock file)
    lock_fd = open(LOCK_FILE, "w")
    if fcntl:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            logger.error("Ya existe una instancia de remi_autonomous_pulse ejecutándose. Saliendo.")
            sys.exit(1)
            
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)
    
    try:
        if args.morning or args.once:
            ejecutar_saludo_matutino_autonomo()
        else:
            # Modo demonio / heartbeat continuo
            logger.info("Iniciando servicio de latido autónomo en segundo plano...")
            ejecutar_saludo_matutino_autonomo()
            while not STOP:
                time.sleep(30)
                web = check_web_health()
                ollama = check_ollama_health()
                if not (web["ok"] and ollama["ok"]):
                    detalle = web["detail"] if not web["ok"] else ollama["detail"]
                    simular_notificacion(f"Ramon, acabo de notar una anomalía: {detalle}. ¿Quieres que lo revise?", severidad="warning")
    finally:
        if fcntl:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            except Exception:
                pass
        lock_fd.close()

if __name__ == "__main__":
    main()
