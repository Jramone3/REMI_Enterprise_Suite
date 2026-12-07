import os
import re
import uuid
import shutil
import subprocess
import urllib.request
import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/audit", tags=["REMI Defensive Audit Pipeline"])

SANDBOX_BASE = "/tmp/remi_audit_sandbox"

class RepoAuditRequest(BaseModel):
    repo_url: str
    platform: str = "Code4rena / Cantina"
    run_forge_tests: bool = True

@router.post("/analyze-repo")
def analyze_repository(req: RepoAuditRequest):
    # Validar que sea una URL HTTPS estándar de Git
    if not re.match(r"^https://(github\.com|gitlab\.com)/[\w.-]+/[\w.-]+(\.git)?$", req.repo_url.strip()):
        raise HTTPException(status_code=400, detail="Solo se permiten URLs HTTPS válidas de GitHub o GitLab.")

    os.makedirs(SANDBOX_BASE, exist_ok=True)
    job_id = str(uuid.uuid4())[:8]
    workdir = os.path.join(SANDBOX_BASE, f"audit_{job_id}")

    try:
        # 1. Clonado superficial en sandbox aislado
        clone_res = subprocess.run(
            ["git", "clone", "--depth", "1", req.repo_url.strip(), workdir],
            capture_output=True, text=True, timeout=60
        )
        if clone_res.returncode != 0:
            raise HTTPException(status_code=400, detail=f"Error clonando repositorio: {clone_res.stderr[:300]}")

        # 2. Análisis estático con Slither (solo detectores de severidad High/Medium)
        slither_out = "Slither no ejecutado o sin contratos Solidity en raíz."
        if shutil.which("slither"):
            s_res = subprocess.run(
                ["slither", ".", "--exclude-informational", "--exclude-low"],
                cwd=workdir, capture_output=True, text=True, timeout=90
            )
            slither_out = (s_res.stdout + "\n" + s_res.stderr)[-3500:]

        # 3. Ejecución de suite de pruebas defensivas con Foundry (forge test)
        forge_out = "Omitido o no es proyecto Foundry."
        tests_passed = False
        if req.run_forge_tests and shutil.which("forge") and os.path.exists(os.path.join(workdir, "foundry.toml")):
            f_res = subprocess.run(
                ["forge", "test", "--no-match-contract", "Deploy"],
                cwd=workdir, capture_output=True, text=True, timeout=120
            )
            forge_out = (f_res.stdout + "\n" + f_res.stderr)[-2500:]
            tests_passed = (f_res.returncode == 0)

        # 4. Síntesis técnica y remediación con el motor LLM unificado
        from main import llm_engine
        prompt = (
            f"Analiza esta salida de auditoría estática (Slither) y pruebas unitarias (Foundry) del repositorio {req.repo_url}.\n"
            f"Identifica únicamente posibles debilidades reales de lógica o control de acceso (descartando falsos positivos obvios) "
            f"y redacta para cada una: 1) Descripción técnica, 2) Impacto arquitectónico, 3) Parche/Remediación recomendada en Solidity.\n\n"
            f"--- SLITHER ---\n{slither_out}\n\n--- FORGE TEST ---\n{forge_out}"
        )
        system_prompt = "Eres REMI, auditor senior de seguridad defensiva en Smart Contracts. Sé preciso, técnico y no inventes hallazgos."
        raw_report = llm_engine.generar(prompt, system_prompt)
        report_text = raw_report.get("respuesta", str(raw_report)) if isinstance(raw_report, dict) else str(raw_report)

        return {
            "job_id": job_id,
            "repository": req.repo_url,
            "draft_audit_report": report_text
        }
    finally:
        # Limpieza automática del sandbox al terminar
        shutil.rmtree(workdir, ignore_errors=True)
