#!/usr/bin/env python3
"""
REMI_CORE - Surgical Auto-Config Engine (Ultra-Robust Extractor)
Enforces strict technical English and clean code extraction.
"""

import os
import sys
import json
import shutil
import subprocess
import argparse
from datetime import datetime

sys.path.append(os.path.dirname(__file__))
from core.remi_unified_llm import RemiUnifiedLLM

ALLOWED_DIRECTORIES = ["remi_autonomous_pulse.py", "core/remi_criterion.py"]
BACKUP_DIR = "/home/ramon/REMI_CORE/bunker/recursos_remi_core/remi_autonomous_pulse/backups"

def ensure_backup(target_file: str):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if os.path.exists(target_file):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(BACKUP_DIR, f"{os.path.basename(target_file)}.{timestamp}.bak")
        shutil.copy2(target_file, backup_path)
        print(f"📦 [SANDBOX]: Backup created at {backup_path}")

def validate_python_syntax(file_path: str) -> bool:
    result = subprocess.run([sys.executable, "-m", "py_compile", file_path], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"❌ [SYNTAX ERROR]: Generated patch failed compilation:\n{result.stderr}")
        return False
    return True

def extract_function(source_code: str, function_name: str) -> str:
    lines = source_code.splitlines()
    capturing = False
    base_indent = 0
    block = []
    
    for line in lines:
        if line.strip().startswith(f"def {function_name}("):
            capturing = True
            base_indent = len(line) - len(line.lstrip())
            block.append(line)
            continue
            
        if capturing:
            if line.strip() == "":
                block.append(line)
                continue
            current_indent = len(line) - len(line.lstrip())
            if current_indent <= base_indent and not line.lstrip().startswith("#"):
                break
            block.append(line)
            
    return "\n".join(block)

def clean_and_extract_python_code(raw_response: str, function_name: str) -> str:
    """Extracts code strictly from markdown blocks or searches for the function definition."""
    code = raw_response
    
    if "```python" in code:
        parts = code.split("```python")
        if len(parts) > 1:
            code = parts[1].split("```")[0]
    elif "```" in code:
        parts = code.split("```")
        if len(parts) > 1:
            code = parts[1]
            
    # Buscar exactamente donde empieza la definición de la función deseada
    target_def = f"def {function_name}("
    if target_def in code:
        idx = code.find(target_def)
        code = code[idx:]
        
    return code.strip()

def request_patch_from_remi(user_instruction: str, function_name: str, current_function_code: str) -> str:
    system_prompt = (
        "You are an expert Python backend developer. "
        "Write ALL code, comments, and docstrings in TECHNICAL ENGLISH. "
        "Output ONLY the python function wrapped inside a ```python markdown block."
    )

    user_prompt = (
        f"Instruction: {user_instruction}\n"
        f"Target function name: {function_name}\n\n"
        f"Current function implementation:\n```python\n{current_function_code}\n```\n\n"
        f"Provide the complete updated function starting with 'def {function_name}(' inside ```python ``` blocks."
    )

    print(f"🤖 [REMI Auto-Config]: Requesting technical English surgical patch for '{function_name}'...")
    llm = RemiUnifiedLLM(default_mode="auto")
    result = llm.generar(prompt=user_prompt, system_prompt=system_prompt)
    
    raw_response = result.get("response", "")
    return clean_and_extract_python_code(raw_response, function_name)

def auto_configure_function(target_file: str, function_name: str, instruction: str):
    print("="*60)
    print(f" 🛡️ REMI_CORE - SURGICAL AUTO-CONFIG (BLOCK: {function_name})")
    print("="*60)

    if target_file not in ALLOWED_DIRECTORIES:
        print(f"❌ Access denied to {target_file}")
        return

    try:
        ensure_backup(target_file)
        
        with open(target_file, "r", encoding="utf-8") as f:
            total_content = f.read()
            
        current_code = extract_function(total_content, function_name)
        if not current_code:
            print(f"❌ Function '{function_name}' not found in {target_file}")
            return

        new_function_block = request_patch_from_remi(instruction, function_name, current_code)
        
        if not new_function_block.startswith(f"def {function_name}("):
            print(f"❌ [REJECTED]: Extracted code does not start with 'def {function_name}('.")
            print("🔄 [ROLLBACK]: Changes discarded. Original file untouched.")
            return

        new_content = total_content.replace(current_code, new_function_block)

        temp_file = f"{target_file}.tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(new_content)

        if validate_python_syntax(temp_file):
            bak_target = f"{target_file}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(target_file, bak_target)
            shutil.move(temp_file, target_file)
            print(f"✅ [SUCCESS]: Function '{function_name}' updated and verified in technical English.")
        else:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            print("🔄 [ROLLBACK]: Changes discarded due to syntax errors. Original file untouched.")

    except Exception as e:
        print(f"❌ [CRITICAL ERROR]: {e}")
    print("="*60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="REMI Surgical Auto-Configuration")
    parser.add_argument("--file", required=True, help="Target file")
    parser.add_argument("--func", required=True, help="Target function name")
    parser.add_argument("--prompt", required=True, help="Instruction")
    args = parser.parse_args()

    auto_configure_function(args.file, args.func, args.prompt)
