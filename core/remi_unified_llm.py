import os
import sys
import json
import time
import logging
import functools
import urllib.request
from openai import OpenAI

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

env_path = os.path.join(parent_dir, ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))

try:
    from core.remi_criterion import obtener_system_prompt_con_criterio
except ImportError:
    from remi_criterion import obtener_system_prompt_con_criterio

logger = logging.getLogger("remi.llm.observability")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(name)s | %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def retry_with_backoff(max_retries=2, backoff_factor=1.2):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempts = 0
            last_exception = None
            while attempts < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempts += 1
                    last_exception = e
                    logger.warning(f"[LLM Resilience] Attempt {attempts}/{max_retries} failed in {func.__name__}: {e}")
                    if attempts < max_retries:
                        time.sleep(backoff_factor ** attempts)
            raise last_exception
        return wrapper
    return decorator


class RemiUnifiedLLM:
    def __init__(self, default_mode="auto"):
        self.mode = default_mode
        self.cerebras_api_key = os.environ.get("CEREBRAS_API_KEY", "").strip("'\"")
        self.ollama_endpoint = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.local_model = os.getenv("OLLAMA_MODEL", "remi:3b")

        self.cerebras_client = OpenAI(
            api_key=self.cerebras_api_key,
            base_url="https://api.cerebras.ai/v1",
            timeout=90.0
        ) if self.cerebras_api_key else None
        self.cerebras_model = "qwen-3.8-27b"

    @retry_with_backoff(max_retries=2, backoff_factor=1.5)
    def _invocar_cerebras(self, prompt, system_prompt):
        start_time = time.time()
        completion = self.cerebras_client.chat.completions.create(
            model=self.cerebras_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=4096,
            timeout=90.0
        )
        latency_ms = round((time.time() - start_time) * 1000, 2)
        msg = completion.choices[0].message
        msg_content = getattr(msg, "content", None) or "[Aviso]: Sin contenido devuelto."
        logger.info(f"[METRIC] Source: cerebras-cloud | Model: {self.cerebras_model} | Latency: {latency_ms}ms")
        return {
            "source": "cerebras-cloud",
            "model": self.cerebras_model,
            "latency_ms": latency_ms,
            "response": msg_content
        }

    @retry_with_backoff(max_retries=1, backoff_factor=1.0)
    def _invocar_ollama(self, prompt, system_prompt):
        start_time = time.time()
        payload = {
            "model": self.local_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "keep_alive": -1,
            "options": {
                "num_ctx": 2048,
                "num_predict": 384,
                "temperature": 0.6
            }
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.ollama_endpoint}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=240.0) as response:
            result = json.loads(response.read().decode("utf-8"))
            latency_ms = round((time.time() - start_time) * 1000, 2)
            message_obj = result.get("message", {})
            response_content = message_obj.get("content", result.get("response", ""))
            logger.info(f"[METRIC] Source: ollama-local | Model: {self.local_model} | Latency: {latency_ms}ms")
            return {
                "source": "ollama-local",
                "model": self.local_model,
                "latency_ms": latency_ms,
                "response": response_content
            }

    def generar(self, prompt, system_prompt=None):
        if not system_prompt:
            system_prompt = obtener_system_prompt_con_criterio()

        if self.mode in ["auto", "cloud"] and self.cerebras_client:
            try:
                return self._invocar_cerebras(prompt, system_prompt)
            except Exception as e:
                if self.mode == "cloud":
                    return {"source": "error", "latency_ms": 0, "response": f"[ERROR CEREBRAS CLOUD]: {str(e)}"}
                logger.info("[LLM Resilience] Falling back to local Ollama...")

        try:
            return self._invocar_ollama(prompt, system_prompt)
        except Exception as e:
            logger.critical(f"[METRIC] Source: fatal_error | Detail: {str(e)}")
            return {"source": "error", "latency_ms": 0, "response": f"[ERROR TOTAL]: {str(e)}"}
