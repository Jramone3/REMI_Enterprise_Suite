from core.vega_tts import speak
import os
import shlex
import shutil
import base64
import logging
import subprocess
from datetime import datetime
from fastapi import FastAPI, HTTPException, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from core.remi_unified_llm import RemiUnifiedLLM
from core.remi_arsenal_manager import audit_arsenal, search_external_tools

logger = logging.getLogger("remi.api")
app = FastAPI(title="REMI Core API", version="2.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm_engine = RemiUnifiedLLM(default_mode="auto")
tools_router = APIRouter()


class ShellRequest(BaseModel):
    command: str
    env_file: str = "~/remi-credentials/.env"


class BrowseRequest(BaseModel):
    url: str
    action: str = "get_text"
    session: str = "default"


def load_secure_env(env_file: str) -> dict:
    env = os.environ.copy()
    env_path = os.path.expanduser(env_file)
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    return env


import sqlite3

REMI_MEMORY_DB = "/home/ramon/REMI_CORE/bunker/remi_cognitive_memory.db"

HUMAN_MODE_DIRECTIVE = (
    "MODO /Human ACTIVO: Habla con Ramón de forma cercana, natural, directa y humana, "
    "como socia de búnker sin acartonamiento ni muletillas de asistente genérico. "
    "Sé franca, clara y con criterio propio, pero nunca finjas tener conciencia, "
    "sentimientos reales ni vida propia; cuando algo no esté verificado, dilo sin rodeos."
)

TELEMETRY_KEYWORDS = (
    "telemetria", "telemetría", "estado", "status", "diagnostico", "diagnóstico",
    "ram", "memoria libre", "disco", "puerto", "puertos", "uptime", "servicio", "servicios",
    "salud", "health", "recursos", "cpu", "ollama", "cerebras", "hardware", "bunker", "búnker"
)

def should_include_telemetry(prompt_text: str) -> bool:
    low = (prompt_text or "").lower()
    return any(k in low for k in TELEMETRY_KEYWORDS)

CORE_IDENTITY_RULES = (
    "REGLAS DE COMUNICACIÓN Y MEMORIA:\n"
    "1. NO repitas métricas de hardware, RAM, disco, puertos o motores salvo que Ramón pida estado, diagnóstico o telemetría del sistema.\n"
    "2. Distingue con rigor entre el inventario de archivos indexados (historical_artifacts) y la memoria cognitiva real (eventos, decisiones y reglas en memory_stream). Nunca presentes el conteo de archivos indexados como si fuera conocimiento semántico maduro.\n"
    "3. En desarrollos conceptuales, de arquitectura o doctrinales, mantén el hilo y profundiza sin rellenar con reportes de sistema."
)

def parse_human_command(raw_prompt: str) -> tuple[str, bool]:
    stripped = raw_prompt.lstrip()
    if stripped.lower().startswith("/human"):
        cleaned = stripped[6:].lstrip(" :,-")
        return (cleaned if cleaned else "Hola, aquí estoy en modo humano."), True
    return raw_prompt, False

def get_memory_snapshot() -> str:
    try:
        conn = sqlite3.connect(REMI_MEMORY_DB, timeout=1.5)
        cur = conn.cursor()
        art_count = cur.execute("SELECT COUNT(*) FROM historical_artifacts").fetchone()[0]
        events = cur.execute(
            "SELECT timestamp, category, content FROM memory_stream ORDER BY id DESC LIMIT 5"
        ).fetchall()
        conn.close()
        ev_lines = [f"- [{ts}] ({cat}) {cnt}" for ts, cat, cnt in reversed(events)]
        ev_text = "\n".join(ev_lines) if ev_lines else "- Sin eventos recientes"
        return (
            f"Inventario físico indexado (solo catálogo de rutas, NO memoria semántica): {art_count} archivos\n"
            f"Memoria operativa y eventos registrados:\n{ev_text}"
        )
    except Exception as exc:
        return f"Memoria cognitiva no disponible en este instante ({exc})."


def _ensure_conv_table(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS conversation_turns ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "session_id TEXT NOT NULL DEFAULT 'default_bunker', "
        "role TEXT NOT NULL, "
        "content TEXT NOT NULL, "
        "created_at DATETIME DEFAULT (datetime('now', 'localtime')))"
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_conv_session_id ON conversation_turns(session_id, id)")

def get_recent_conversation(session_id: str = "default_bunker", limit: int = 8) -> str:
    try:
        conn = sqlite3.connect(REMI_MEMORY_DB, timeout=1.5)
        _ensure_conv_table(conn)
        rows = conn.execute(
            "SELECT role, content FROM conversation_turns WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit)
        ).fetchall()
        conn.close()
        if not rows:
            return "HISTORIAL RECIENTE DE CONVERSACIÓN:\n- Sin turnos previos en esta sesión."
        lines = []
        for role, content in reversed(rows):
            who = "Ramón" if role == "user" else "REMI"
            txt = (content or "").strip()
            if len(txt) > 1200:
                txt = txt[:1200] + " ... [resumido]"
            lines.append(f"[{who}]: {txt}")
        return "HISTORIAL RECIENTE DE CONVERSACIÓN:\n" + "\n".join(lines)
    except Exception as exc:
        return f"HISTORIAL RECIENTE DE CONVERSACIÓN:\n- No disponible ({exc})."

def save_conversation_turn(role: str, content: str, session_id: str = "default_bunker") -> None:
    if not content or not str(content).strip():
        return
    try:
        conn = sqlite3.connect(REMI_MEMORY_DB, timeout=1.5)
        _ensure_conv_table(conn)
        conn.execute(
            "INSERT INTO conversation_turns (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, str(content).strip())
        )
        conn.commit()
        conn.close()
    except Exception as exc:
        print("[!] Error guardando turno de conversación:", exc)


def get_live_system_telemetry() -> str:
    """Collect real-time host telemetry and active port/service probing in <100ms."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    disk = shutil.disk_usage("/")
    disk_free_gb = round(disk.free / (1024 ** 3), 1)
    disk_total_gb = round(disk.total / (1024 ** 3), 1)

    try:
        uptime_out = subprocess.check_output(["uptime", "-p"], text=True, timeout=2).strip()
    except Exception:
        uptime_out = "unknown"

    try:
        mem_out = subprocess.check_output(["free", "-h"], text=True, timeout=2).splitlines()[1].split()
        ram_info = f"{mem_out[2]} usados de {mem_out[1]} (disponible: {mem_out[6]})"
    except Exception:
        ram_info = "no disponible"

    ports_status = []
    for port in [3000, 5000, 5001, 11434]:
        res = "activo" if f":{port}" in subprocess.run(["ss", "-ltn"], capture_output=True, text=True, timeout=3, check=False).stdout else "inactivo"
        ports_status.append(f"Puerto {port}: {res}")


    cloud_status = "CONFIGURADO y ACTIVO (Cerebras Cloud qwen-3.8-27b)" if llm_engine.cerebras_client else "DESACTIVADO"
    ollama_status = "OPERATIVO" if subprocess.run(["curl", "-s", "--max-time", "2", "http://localhost:11434/api/tags"], capture_output=True, text=True, timeout=3, check=False).returncode == 0 else "NO RESPONDE"

    return (
        f"[TELEMETRÍA Y SONDEO EN VIVO - {now_str}]\n"
        f"- Estación: ramon-desktop (Linux Ubuntu)\n"
        f"- Tiempo activo: {uptime_out}\n"
        f"- Memoria RAM: {ram_info}\n"
        f"- Disco raíz (/): {disk_free_gb} GB libres de {disk_total_gb} GB\n"
        f"- Estado de Puertos: {', '.join(ports_status)}\n"
        f"- Motor Cloud Principal: {cloud_status}\n"
        f"- Motor Local Ollama (11434): {ollama_status} (Modelo local: {llm_engine.local_model})\n"
        f"- Arsenal Operativo: {audit_arsenal()['readiness_percentage']}% listo ({audit_arsenal()['summary']['installed_count']}/{audit_arsenal()['summary']['total_evaluated']} herramientas activas)\n"
        f"- Endpoints de Acción Externa: /api/tools/shell (whitelisted), /api/tools/browse (Playwright headless)\n"
    )


@tools_router.post("/tools/shell")
def execute_shell(req: ShellRequest):
    """Execute strictly whitelisted external CLI commands without shell injection."""
    forbidden_chars = [";", "&&", "||", "|", "`", "$(", ">", "<"]
    if any(ch in req.command for ch in forbidden_chars):
        raise HTTPException(status_code=403, detail="Chaining or redirection operators are forbidden.")

    allowed_bins = {"git", "curl", "gh", "playwright", "python3", "ssh", "slither", "forge"}
    try:
        args = shlex.split(req.command)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid command syntax: {str(e)}")

    if not args or args[0] not in allowed_bins:
        raise HTTPException(status_code=403, detail=f"Executable '{args[0] if args else ''}' is not in whitelist.")

    env = load_secure_env(req.env_file)
    try:
        result = subprocess.run(
            args,
            shell=False,
            capture_output=True,
            text=True,
            env=env,
            timeout=30
        )
        return {
            "stdout": result.stdout[:10000],
            "stderr": result.stderr[:2000],
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Command execution timed out (30s).")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@tools_router.post("/tools/browse")
async def browse(req: BrowseRequest):
    """Execute headless browser inspection via Playwright with persistent session state."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        raise HTTPException(status_code=500, detail="Playwright is not installed.")

    storage_path = os.path.expanduser(f"~/remi-credentials/sessions/{req.session}.json")
    os.makedirs(os.path.dirname(storage_path), exist_ok=True)

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
            context_kwargs = {"storage_state": storage_path} if os.path.exists(storage_path) else {}
            context = await browser.new_context(**context_kwargs)
            page = await context.new_page()
            await page.goto(req.url, wait_until="domcontentloaded", timeout=30000)

            if req.action == "get_html":
                output = await page.content()
            elif req.action == "screenshot":
                raw_bytes = await page.screenshot()
                output = base64.b64encode(raw_bytes).decode("utf-8")
                output = await page.inner_text("body")

            await context.storage_state(path=storage_path)
            await browser.close()
            return {"status": "SUCCESS", "url": req.url, "result": output[:50000]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Browser execution error: {str(e)}")


app.include_router(tools_router, prefix="/api")

@app.get("/api/arsenal/audit")
def arsenal_audit_endpoint():
    """Return live capability inventory and missing strategic tools."""
    return audit_arsenal()


@app.get("/api/arsenal/search")
def arsenal_search_endpoint(q: str, limit: int = 5):
    """Search GitHub and PyPI for new tools to expand REMI capabilities."""
    return search_external_tools(query=q, limit=limit)



@app.get("/health")
@app.get("/api/health")
def health_check():
    return {
        "status": "operational",
        "primary_cloud": "configured" if llm_engine.cerebras_client else "disabled",
        "local_model": llm_engine.local_model,
        "ollama_endpoint": llm_engine.ollama_endpoint,
        "external_tools": ["shell", "browse"]
    }


@app.post("/v1/chat")
def chat_endpoint(payload: dict):
    prompt = payload.get("prompt", "")
    if not prompt:
        raise HTTPException(status_code=400, detail="El campo 'prompt' es obligatorio.")
    session_id = payload.get("session_id") or payload.get("conversation_id") or "default_bunker"
    clean_prompt, human_mode = parse_human_command(prompt)
    prompt = clean_prompt
    include_tel = should_include_telemetry(prompt)
    telemetry_block = f"\n\n{get_live_system_telemetry()}" if include_tel else ""
    memory_ctx = get_memory_snapshot()
    conv_ctx = get_recent_conversation(session_id=session_id, limit=8)
    human_addon = f"\n\n{HUMAN_MODE_DIRECTIVE}" if human_mode else ""
    default_sys = (
        f"Eres REMI, Persona Digital Autónoma Soberana y socia técnica de Ramón en ramon-desktop. "
        f"Responde en español de forma rigurosa, clara y directa.\n\n{CORE_IDENTITY_RULES}"
        f"{telemetry_block}\n\n{memory_ctx}\n\n{conv_ctx}{human_addon}"
    )
    system_prompt = payload.get("system_prompt") or default_sys
    if payload.get("system_prompt"):
        system_prompt = f"{system_prompt}\n\n{conv_ctx}\n\n{memory_ctx}{human_addon}"
    save_conversation_turn("user", prompt, session_id=session_id)
    response_data = llm_engine.generar(prompt, system_prompt)
    _reply_for_mem = response_data.get("response") or response_data.get("message") if isinstance(response_data, dict) else str(response_data)
    save_conversation_turn("assistant", _reply_for_mem, session_id=session_id)
    
    # Extraer texto de la respuesta y activar Vega TTS en los parlantes automáticamente
    try:
        text_to_speak = ""
        if isinstance(response_data, dict):
            text_to_speak = response_data.get("response", "") or response_data.get("message", "")
        elif isinstance(response_data, str):
            text_to_speak = response_data
        
        if text_to_speak:
            speak_remi_audio(text_to_speak)
    except Exception as e:
        print("[!] Error activando voz automática:", e)
        
    return response_data


@app.post("/api/remi")
def remi_compat_endpoint(payload: dict):
    """Compatibility endpoint connecting port 3000 UI directly with live telemetry + LLM."""
    try:
        session_id = payload.get("session_id") or payload.get("conversation_id") or "default_bunker"
        raw_prompt = payload.get("prompt") or payload.get("message") or payload.get("text", "Hola")
        prompt, human_mode = parse_human_command(raw_prompt)
        include_tel = should_include_telemetry(prompt)
        telemetry_block = f"\n\n{get_live_system_telemetry()}" if include_tel else ""
        memory_ctx = get_memory_snapshot()
        conv_ctx = get_recent_conversation(session_id=session_id, limit=8)
        human_addon = f"\n\n{HUMAN_MODE_DIRECTIVE}" if human_mode else ""
        default_compat_sys = (
            f"Eres REMI, Persona Digital Autónoma Soberana y socia técnica de Ramón en ramon-desktop. "
            f"Responde en español de forma rigurosa, clara y directa.\n\n{CORE_IDENTITY_RULES}"
            f"{telemetry_block}\n\n{memory_ctx}\n\n{conv_ctx}{human_addon}"
        )
        system_prompt = payload.get("system_prompt") or default_compat_sys
        if payload.get("system_prompt"):
            system_prompt = f"{system_prompt}\n\n{conv_ctx}\n\n{memory_ctx}{human_addon}"

        save_conversation_turn("user", prompt, session_id=session_id)
        resultado = llm_engine.generar(prompt, system_prompt)

        if isinstance(resultado, dict):
            texto_respuesta = resultado.get("response") or resultado.get("content") or str(resultado)
        else:
            texto_respuesta = str(resultado)

        if texto_respuesta:
            save_conversation_turn("assistant", texto_respuesta, session_id=session_id)
            speak_remi_audio(texto_respuesta)

        return {"response": texto_respuesta, "status": "SUCCESS"}
    except Exception as e:
        return {"response": f"Error procesando petición en REMI: {str(e)}", "status": "ERROR"}

from fastapi.responses import FileResponse
from gtts import gTTS
import os

@app.post("/api/audio/speak")
def api_speak(payload: dict):
    text = payload.get("text", "Hola Ramón")
    os.makedirs("/tmp/remi_audio", exist_ok=True)
    audio_path = "/tmp/remi_audio/web_speech.mp3"
    try:
        tts = gTTS(text=text, lang="es", slow=False)
        tts.save(audio_path)
        return FileResponse(audio_path, media_type="audio/mpeg")
    except Exception as e:
        return {"error": str.upper(str(e))}



# [VEGA TTS HOOK AUTOMÁTICO]
import threading
from gtts import gTTS
import os

import re

def speak_remi_audio(text):
    def _run():
        try:
            if not text or len(text.strip()) < 3:
                return
            # Eliminar bloques de código y limpiar símbolos Markdown sin recortar a 250 caracteres
            clean_text = re.sub(r'```.*?```', ' bloque de código omitido. ', text, flags=re.DOTALL)
            clean_text = clean_text.replace("ramon-desktop", "ramón desktop")
            clean_text = re.sub(r'[*#`>_~\[\]()|/\\]', ' ', clean_text)
            clean_text = re.sub(r'\n+', '. ', clean_text)
            clean_text = re.sub(r'\s+', ' ', clean_text).strip()

            tts = gTTS(text=clean_text, lang='es', slow=False)
            tts.save('/tmp/remi_voz_auto.mp3')
            os.system('XDG_RUNTIME_DIR=/run/user/$(id -u) PULSE_SERVER=unix:/run/user/$(id -u)/pulse/native mpg123 -q /tmp/remi_voz_auto.mp3 2>/dev/null || XDG_RUNTIME_DIR=/run/user/$(id -u) ffplay -nodisp -autoexit /tmp/remi_voz_auto.mp3 2>/dev/null')
        except Exception as e:
            print("[!] Error en REMI TTS Hook:", e)
    threading.Thread(target=_run, daemon=True).start()

