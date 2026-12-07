#!/usr/bin/env python3
"""
Deterministic patch script for remi_autonomous_pulse.py
Updates 'ejecutar_saludo_matutino_autonomo' with advanced system integrity checks
written in technical English, keeping operator output in Spanish.
"""

import os
import sys
import subprocess

TARGET_FILE = "remi_autonomous_pulse.py"

NEW_FUNCTION = '''def ejecutar_saludo_matutino_autonomo():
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
'''

def apply_patch():
    if not os.path.exists(TARGET_FILE):
        print(f"❌ Error: {TARGET_FILE} no encontrado.")
        return

    with open(TARGET_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Locate the target function to replace
    start_marker = "def ejecutar_saludo_matutino_autonomo("
    if start_marker not in content:
        print(f"❌ Error: No se encontró la función {start_marker} en {TARGET_FILE}")
        return

    start_idx = content.find(start_marker)
    # Find the next function definition or end of file
    next_def_idx = content.find("\ndef ", start_idx + len(start_marker))
    
    if next_def_idx != -1:
        updated_content = content[:start_idx] + NEW_FUNCTION + "\n" + content[next_def_idx:]
    else:
        updated_content = content[:start_idx] + NEW_FUNCTION

    # Write temporary file and compile-test
    temp_file = f"{TARGET_FILE}.tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(updated_content)

    compile_res = subprocess.run([sys.executable, "-m", "py_compile", temp_file], capture_output=True, text=True)
    if compile_res.returncode == 0:
        os.replace(temp_file, TARGET_FILE)
        print("✅ [ÉXITO]: Parche aplicado directamente y validado por sintaxis con éxito.")
    else:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        print(f"❌ [ERROR DE SINTAXIS]: El parche falló la compilación:\n{compile_res.stderr}")

if __name__ == "__main__":
    apply_patch()
