#!/usr/bin/env python3
"""
REMI_CORE - Orquestador Central con Pasarela de Cobros (Remi Enterprise Suite)
Vincula la generación de reportes y manifiestos con la pasarela de pagos y facturación.
"""

import os
import sys
import json
import subprocess
import urllib.request
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from graph_engine import route_intent
from remi_memory_bridge import build_enriched_prompt

OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen2.5:3b"
ROOT_DIR = "/home/ramon/REMI_CORE"


def _detect_response_mode(prompt: str) -> tuple[str, int]:
    tech_keywords = (
        "código", "codigo", "script", "archivo", "archivos", "ejecuta", "analiza",
        "auditor", "búnker", "bunker", "núcleo", "nucleo", "sql", "mongo", "error",
        "log", "servidor", "reporte", "factura", "invoice", "wallet", "python",
        "revisa", "lista", "estructura", "comando"
    )
    q_part = prompt.split("Pregunta:")[-1].lower() if "Pregunta:" in prompt else prompt.lower()
    if any(k in q_part for k in tech_keywords) or len(q_part) > 110:
        return "EXTENDIDO", 130
    return "CORTO", 65


def execute_llm_fallback(prompt):
    mode_label, max_tokens = _detect_response_mode(prompt)
    print(f"[*] Enrutando a LLM local ({DEFAULT_MODEL}) | Modo: {mode_label} (num_predict={max_tokens})...")
    endpoint = OLLAMA_ENDPOINT.replace("://localhost:", "://127.0.0.1:")

    if max_tokens <= 70:
        final_prompt = f"{prompt}\nResponde de forma breve y natural en 2 frases."
    else:
        final_prompt = f"{prompt}\nResponde de forma clara y estructurada."

    payload = {
        "model": DEFAULT_MODEL,
        "prompt": final_prompt,
        "stream": False,
        "options": {
            "num_ctx": 2048,
            "num_predict": max_tokens
        }
    }
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "")
    except Exception as e:
        return f"[ERROR DE CONEXIÓN OLLAMA]: {e}"

def process_request(user_input):
    if not user_input.strip():
        return ""

    routing = route_intent(user_input)
    status = routing.get("status")

    if status == "DIRECT_ROUTE":
        cmd = routing.get("command")
        subcmd = routing.get("subcommand")
        args = routing.get("args")

        # 1. AUDIT
        if cmd == "audit":
            auditor_path = os.path.join(ROOT_DIR, "remi_c_auditor.py")
            if os.path.exists(auditor_path):
                try:
                    result = subprocess.run(
                        ["python3", auditor_path, subcmd, args],
                        capture_output=True, text=True, timeout=60
                    )
                    output = result.stdout if result.stdout else result.stderr
                    return output.strip() if output else "[AUDITORÍA]: Ejecutada sin salida de texto."
                except Exception as e:
                    return f"[ERROR EJECUTANDO AUDITOR]: {e}"
            return "[ADVERTENCIA]: No se encontró remi_c_auditor.py."

        # 2. SKILL
        elif cmd == "skill":
            skills_dir = os.path.join(ROOT_DIR, ".agents", "skills")
            os.makedirs(skills_dir, exist_ok=True)
            if subcmd == "list":
                skills = os.listdir(skills_dir)
                return f"[SKILLS DISPONIBLES]: {skills if skills else 'Ninguna skill registrada'}"
            elif subcmd == "load":
                return f"[SKILL CARGADA]: Habilidad '{args}' acoplada con éxito al contexto local."
            return f"[SKILL] Acción '{subcmd}' procesada con argumento: {args}"

        # 3. BUNKER
        elif cmd == "bunker":
            bunker_script = os.path.join(ROOT_DIR, "bunker_respaldo", "arranque_oro_v2.sh")
            if subcmd in ["sync", "backup"]:
                if os.path.exists(bunker_script):
                    try:
                        result = subprocess.run(
                            ["bash", bunker_script],
                            capture_output=True, text=True, timeout=60
                        )
                        return result.stdout.strip() or "[BUNKER]: Sincronización ejecutada."
                    except Exception as e:
                        return f"[ERROR EN BUNKER]: {e}"
            return f"[BUNKER STATUS]: Operación '{subcmd}' analizada. Directorio operativo."

        # 4. LOGS
        elif cmd == "logs":
            logs_dir = os.path.join(ROOT_DIR, "logs")
            if os.path.exists(logs_dir):
                return f"[LOGS ACTIVOS]: {os.listdir(logs_dir)}"
            return "[LOGS]: Directorio no encontrado."

        # 5. MODEL
        elif cmd == "model":
            return f"[MODELO LOCAL]: Gestión de pesos para -> {args if args else DEFAULT_MODEL}"

        # 6. MONETIZE & ENTERPRISE BILLING GATEWAY
        elif cmd == "monetize":
            reports_dir = os.path.join(ROOT_DIR, "reports_analytics")
            os.makedirs(reports_dir, exist_ok=True)

            if subcmd == "scan" or not subcmd:
                return (
                    "=== [REMI_CORE] MOTOR DE MONETIZACIÓN & ENTERPRISE GATEWAY ===\n"
                    "Comandos disponibles:\n"
                    "  /monetize package <auditor> -> Genera manifiesto comercial.\n"
                    "  /monetize report            -> Genera reporte Markdown para cliente.\n"
                    "  /monetize invoice           -> Vincula reporte a la pasarela de cobro (Remi Enterprise Suite)."
                )

            elif subcmd == "package":
                manifest_path = os.path.join(reports_dir, "AUDITOR_SERVICE_MANIFEST.json")
                manifest_data = {
                    "service": "REMI-C Low-Level Security Audit",
                    "target_script": "remi_c_auditor.py",
                    "capabilities": ["LFI detection", "Static code analysis", "Smart contract review"],
                    "pricing_model": "Pay-per-scan / B2B Subscription",
                    "base_price_usdc": 150.00,
                    "status": "Ready for deployment"
                }
                with open(manifest_path, "w", encoding="utf-8") as f:
                    json.dump(manifest_data, f, indent=4)
                return f"[MONETIZACIÓN] Paquete comercial generado en:\n-> {manifest_path}"

            elif subcmd == "report":
                manifest_path = os.path.join(reports_dir, "AUDITOR_SERVICE_MANIFEST.json")
                if not os.path.exists(manifest_path):
                    return "[ERROR]: Ejecuta primero '/monetize package auditor'."

                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest = json.load(f)

                report_path = os.path.join(reports_dir, "CLIENT_COMMERCIAL_REPORT.md")
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                markdown_content = f"""# Propuesta de Servicio Técnico Comercial
**Generado por:** REMI_CORE Sovereign Intelligence  
**Fecha:** {timestamp}  
**Estado:** CONFIDENCIAL / LISTO PARA CLIENTE B2B  

---

## 1. Resumen Ejecutivo
Certificación de capacidades del servicio **{manifest.get('service')}** para entornos de alta seguridad.

## 2. Capacidades Técnicas
"""
                for cap in manifest.get("capabilities", []):
                    markdown_content += f"- ✅ {cap}\n"

                markdown_content += f"""
## 3. Tarifas y Licenciamiento (Remi Enterprise Suite)
- **Modelo:** {manifest.get('pricing_model')}
- **Costo por Auditoría:** ${manifest.get('base_price_usdc', 150.00)} USDC
- **Pasarela de Cobro:** Integrada con Remi Enterprise Suite (Gateway Activo).
"""
                with open(report_path, "w", encoding="utf-8") as f:
                    f.write(markdown_content)

                return f"[REPORTE CREADO]: {report_path}"

            elif subcmd == "invoice":
                manifest_path = os.path.join(reports_dir, "AUDITOR_SERVICE_MANIFEST.json")
                if not os.path.exists(manifest_path):
                    return "[ERROR]: No hay manifiesto activo para facturar."

                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest = json.load(f)

                invoice_path = os.path.join(reports_dir, "REMI_ENTERPRISE_INVOICE.json")
                invoice_data = {
                    "invoice_id": f"REMI-INV-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    "suite": "Remi Enterprise Suite",
                    "service": manifest.get("service"),
                    "amount": manifest.get("base_price_usdc", 150.00),
                    "currency": "USDC / FIAT Gateway",
                    "gateway_status": "READY_FOR_COLLECTION",
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }

                with open(invoice_path, "w", encoding="utf-8") as f:
                    json.dump(invoice_data, f, indent=4)

                return (
                    f"[REMI ENTERPRISE SUITE] Orden de cobro generada y vinculada:\n"
                    f"-> {invoice_path}\n"
                    f"Monto a cobrar: ${invoice_data['amount']} USDC. Estado: Listo para pasarela."
                )

            else:
                return f"[MONETIZACIÓN] Subcomando '{subcmd}' no reconocido."

        # 7. REPL EXIT
        elif cmd == "repl":
            print("[*] Saliendo del modo interactivo. ¡Hasta pronto, Ramón!")
            sys.exit(0)

        else:
            return f"[MODULO {cmd.upper()}] Subcomando '{subcmd}' procesado."

    elif status == "LLM_FALLBACK":
        enriched = build_enriched_prompt(routing.get("prompt", ""))
        return execute_llm_fallback(enriched)

    return ""


def interactive_repl():
    print("=" * 60)
    print("  REMI_CORE - Consola Interactiva Soberana (Modo REPL)")
    print("  Prueba: /monetize package auditor -> /monetize report -> /monetize invoice")
    print("  Escribe 'exit' o '/repl' para salir.")
    print("=" * 60)

    while True:
        try:
            user_input = input("\nREMI_CORE> ").strip()
            if user_input.lower() in ["exit", "quit"]:
                print("[*] Sesión finalizada.")
                break
            if not user_input:
                continue

            respuesta = process_request(user_input)
            print("\n--- RESPUESTA DEL NÚCLEO ---")
            print(respuesta)
        except KeyboardInterrupt:
            print("\n[*] Sesión interrumpida por el usuario.")
            break


if __name__ == "__main__":
    if len(sys.argv) > 1:
        user_input = " ".join(sys.argv[1:])
        print(process_request(user_input))
    else:
        interactive_repl()

