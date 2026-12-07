import os
import shutil
import subprocess
import importlib.util
from typing import Dict, List, Any
import httpx


STRATEGIC_CATALOG: List[Dict[str, str]] = [
    # --- Core & External Action ---
    {"name": "git", "type": "bin", "category": "VCS & Repos", "purpose": "Control de versiones y sync con GitHub", "install_cmd": "sudo apt install -y git"},
    {"name": "gh", "type": "bin", "category": "VCS & Repos", "purpose": "GitHub CLI oficial para PRs, issues y releases", "install_cmd": "sudo apt install -y gh"},
    {"name": "curl", "type": "bin", "category": "Network & API", "purpose": "Cliente HTTP/API rápido en CLI", "install_cmd": "sudo apt install -y curl"},
    {"name": "jq", "type": "bin", "category": "Data Processing", "purpose": "Procesamiento y filtrado JSON de alta velocidad", "install_cmd": "sudo apt install -y jq"},
    {"name": "playwright", "type": "py", "category": "Web Automation", "purpose": "Navegador Chromium headless con sesiones persistentes", "install_cmd": "pip install playwright && python3 -m playwright install chromium"},
    {"name": "httpx", "type": "py", "category": "Network & API", "purpose": "Cliente HTTP asíncrono moderno para APIs", "install_cmd": "pip install httpx"},

    # --- Web3 & Smart Contract Security ---
    {"name": "slither", "type": "bin", "category": "Web3 Security", "purpose": "Analizador estático líder de vulnerabilidades Solidity", "install_cmd": "pip install slither-analyzer"},
    {"name": "forge", "type": "bin", "category": "Web3 Security", "purpose": "Foundry test runner y fuzzing de contratos inteligentes", "install_cmd": "curl -L https://foundry.paradigm.xyz | bash"},
    {"name": "solc-select", "type": "bin", "category": "Web3 Security", "purpose": "Gestor de versiones del compilador Solidity", "install_cmd": "pip install solc-select"},
    {"name": "wapiti", "type": "bin", "category": "Pentesting", "purpose": "Escáner de vulnerabilidades web de caja negra", "install_cmd": "pipx install wapiti3"},

    # --- Memory, Vector Search & AI ---
    {"name": "chromadb", "type": "py", "category": "Local Vector Memory", "purpose": "Base de datos vectorial local para indexar archivos REMI_CORE", "install_cmd": "pip install chromadb"},
    {"name": "sentence_transformers", "type": "py", "category": "Local Vector Memory", "purpose": "Generación de embeddings semánticos offline", "install_cmd": "pip install sentence-transformers"},
    {"name": "ollama", "type": "bin", "category": "Local Inference", "purpose": "Motor de inferencia LLM local offline", "install_cmd": "curl -fsSL https://ollama.com/install.sh | sh"},
    {"name": "whisper-cli", "type": "bin", "category": "Audio Perception", "purpose": "Transcripción local de voz a texto en CPU", "install_cmd": "Compilar whisper.cpp en /usr/local/bin"},

    # --- MCP, Notion & Comms ---
    {"name": "fastmcp", "type": "py", "category": "MCP & Integration", "purpose": "Framework rápido para servidores Model Context Protocol", "install_cmd": "pip install fastmcp"},
    {"name": "notion_client", "type": "py", "category": "MCP & Integration", "purpose": "SDK oficial de Python para API de Notion", "install_cmd": "pip install notion-client"},
    {"name": "imapclient", "type": "py", "category": "Sovereign Comms", "purpose": "Cliente IMAP robusto para automatización de Proton Mail", "install_cmd": "pip install imapclient"},

    # --- System & Forensics ---
    {"name": "nmap", "type": "bin", "category": "Network Defense", "purpose": "Auditoría de puertos y descubrimiento de red", "install_cmd": "sudo apt install -y nmap"},
    {"name": "rkhunter", "type": "bin", "category": "Host Defense", "purpose": "Detección de rootkits e integridad del sistema", "install_cmd": "sudo apt install -y rkhunter"},
    {"name": "docker", "type": "bin", "category": "Containers", "purpose": "Aislamiento de servicios y despliegue soberano", "install_cmd": "sudo apt install -y docker.io"},
]


def _check_binary(bin_name: str) -> bool:
    if shutil.which(bin_name):
        return True
    extra_paths = [
        os.path.expanduser(f"~/.local/bin/{bin_name}"),
        os.path.expanduser(f"~/.foundry/bin/{bin_name}"),
        f"/usr/local/bin/{bin_name}",
    ]
    return any(os.path.isfile(p) and os.access(p, os.X_OK) for p in extra_paths)


def _check_python_pkg(pkg_name: str) -> bool:
    return importlib.util.find_spec(pkg_name) is not None


def audit_arsenal() -> Dict[str, Any]:
    """Audit installed capabilities vs strategic catalog and detect missing tools."""
    installed = []
    missing = []

    for item in STRATEGIC_CATALOG:
        is_present = (
            _check_binary(item["name"])
            if item["type"] == "bin"
            else _check_python_pkg(item["name"])
        )
        entry = {
            "name": item["name"],
            "category": item["category"],
            "purpose": item["purpose"],
        }
        if is_present:
            installed.append(entry)
        else:
            entry["install_cmd"] = item["install_cmd"]
            missing.append(entry)

    total = len(STRATEGIC_CATALOG)
    readiness_pct = round((len(installed) / total) * 100, 1) if total else 0.0

    return {
        "station": "ramon-desktop",
        "readiness_percentage": readiness_pct,
        "summary": {
            "total_evaluated": total,
            "installed_count": len(installed),
            "missing_count": len(missing),
        },
        "installed_tools": installed,
        "missing_recommendations": missing,
    }


def search_external_tools(query: str, limit: int = 5) -> Dict[str, Any]:
    """Search GitHub repositories and PyPI packages for new tools to expand REMI."""
    results = {"query": query, "github_repos": [], "pypi_exact": None}

    try:
        gh_resp = httpx.get(
            "https://api.github.com/search/repositories",
            params={"q": query, "sort": "stars", "order": "desc", "per_page": limit},
            headers={"Accept": "application/vnd.github+json"},
            timeout=10.0,
        )
        if gh_resp.status_code == 200:
            for repo in gh_resp.json().get("items", []):
                results["github_repos"].append({
                    "full_name": repo.get("full_name"),
                    "stars": repo.get("stargazers_count"),
                    "description": repo.get("description"),
                    "url": repo.get("html_url"),
                })
    except Exception as e:
        results["github_error"] = str(e)

    try:
        pkg_slug = query.strip().lower().replace(" ", "-")
        pypi_resp = httpx.get(f"https://pypi.org/pypi/{pkg_slug}/json", timeout=8.0)
        if pypi_resp.status_code == 200:
            info = pypi_resp.json().get("info", {})
            results["pypi_exact"] = {
                "name": info.get("name"),
                "version": info.get("version"),
                "summary": info.get("summary"),
                "install_cmd": f"pip install {info.get('name')}",
            }
    except Exception:
        pass

    return results
