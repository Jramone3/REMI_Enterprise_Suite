#!/usr/bin/env python3
import os
import signal
import subprocess
import sys
import time
import urllib.request

HOST = "127.0.0.1"
PORT = int(os.getenv("REMI_PORT", "5000"))
REPO_DIR = os.getenv("REMI_REPO_DIR", "/home/ramon/REMI_CORE/repos/REMI_IA_Core")
LOG_FILE = os.getenv("REMI_SERVER_LOG", "/tmp/remi_server.log")
INTERVAL = int(os.getenv("REMI_CHECK_INTERVAL", "20"))

RUNNING = True


def _handle_stop(signum, frame):
    global RUNNING
    RUNNING = False


def is_healthy() -> bool:
    url = f"http://{HOST}:{PORT}/"
    try:
        with urllib.request.urlopen(url, timeout=3) as resp:
            return 200 <= resp.status < 500
    except Exception:
        return False


def start_server() -> subprocess.Popen:
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    log_fp = open(LOG_FILE, "a", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server:app", "--host", HOST, "--port", str(PORT)],
        cwd=REPO_DIR,
        stdout=log_fp,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    log_fp.close()
    return proc


def main():
    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    proc = None
    while RUNNING:
        if not is_healthy():
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            proc = start_server()
            time.sleep(2)
        time.sleep(INTERVAL)

    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
