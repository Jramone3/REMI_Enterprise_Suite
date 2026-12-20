#!/usr/bin/env python3
"""
Puente cognitivo ligero para REMI_CORE.
Combina memoria persistente en SQLite (remi_cognitive_memory.db)
y consultas acotadas a MongoDB Atlas sin saturar RAM ni bloquear el REPL.
"""

import os
import re
import sqlite3
from typing import List, Dict, Any

ROOT_DIR = "/home/ramon/REMI_CORE"
SQLITE_PATH = os.path.join(ROOT_DIR, "bunker", "remi_cognitive_memory.db")
NUCLEO_ACTIVO_DIR = os.path.join(ROOT_DIR, "core", "nucleo_activo")

SENSITIVE_PATTERNS = [
    (re.compile(r"0x[a-fA-F0-9]{10,40}"), "[ADDR_MASKED]"),
    (re.compile(r"(?i)(api[_-]?key|secret|token|password|private[_-]?key)\s*[:=]\s*['\"]?[^\s'\"]+['\"]?"), r"\1=[REDACTED]"),
    (re.compile(r"mongodb(?:\+srv)?://[^\s'\"]+", re.IGNORECASE), "[MONGO_URI_MASKED]"),
]


def mask_sensitive(text: str) -> str:
    if not text:
        return ""
    cleaned = text
    for pattern, repl in SENSITIVE_PATTERNS:
        cleaned = pattern.sub(repl, cleaned)
    return cleaned


def _extract_keywords(prompt: str, max_terms: int = 4) -> List[str]:
    stop = {
        "para", "como", "cómo", "qué", "que", "con", "por", "del", "las", "los",
        "una", "uno", "unos", "unas", "este", "esta", "estos", "estas", "sobre",
        "dime", "explica", "revisa", "haz", "hace", "hacer", "tiene", "tienen",
        "remi", "sistema", "memoria", "archivo", "archivos", "tenemos", "búnker",
        "bunker", "núcleo", "nucleo", "activo"
    }
    words = re.findall(r"[a-zA-Z0-9_\-]{3,}", prompt.lower())
    keywords: List[str] = []
    for w in words:
        if w not in stop and w not in keywords:
            keywords.append(w)
        if len(keywords) >= max_terms:
            break
    return keywords


def query_sqlite_memory(prompt: str, limit_stream: int = 2, limit_artifacts: int = 2) -> Dict[str, Any]:
    result: Dict[str, Any] = {"stream": [], "artifacts": []}
    if not os.path.exists(SQLITE_PATH):
        return result

    keywords = _extract_keywords(prompt)

    try:
        uri = f"file:{SQLITE_PATH}?mode=ro"
        with sqlite3.connect(uri, uri=True, timeout=3.0) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()

            # 1. Entradas recientes en memory_stream (columna real: timestamp)
            cur.execute(
                "SELECT id, category, content, timestamp FROM memory_stream ORDER BY id DESC LIMIT ?",
                (limit_stream,)
            )
            for row in cur.fetchall():
                result["stream"].append({
                    "category": row["category"] or "stream",
                    "content": mask_sensitive((row["content"] or "")[:140]),
                    "at": row["timestamp"] or ""
                })

            # 2. Coincidencias o últimos artefactos en historical_artifacts
            rows = []
            if keywords:
                like_clauses = " OR ".join(["(LOWER(file_path) LIKE ? OR LOWER(snippet_preview) LIKE ?)"] * len(keywords))
                params: List[Any] = []
                for kw in keywords:
                    like_val = f"%{kw}%"
                    params.extend([like_val, like_val])
                params.append(limit_artifacts)
                cur.execute(
                    f"""
                    SELECT file_path, file_type, snippet_preview
                    FROM historical_artifacts
                    WHERE {like_clauses}
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    params
                )
                rows = cur.fetchall()

            if not rows:
                cur.execute(
                    """
                    SELECT file_path, file_type, snippet_preview
                    FROM historical_artifacts
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit_artifacts,)
                )
                rows = cur.fetchall()

            for row in rows:
                result["artifacts"].append({
                    "path": mask_sensitive(row["file_path"] or ""),
                    "type": row["file_type"] or "",
                    "preview": mask_sensitive((row["snippet_preview"] or "")[:120])
                })

    except sqlite3.Error as exc:
        result["error"] = f"SQLite read error: {exc}"

    return result


def query_mongo_memory(prompt: str) -> Dict[str, Any]:
    """
    Consulta acotada a MongoDB Atlas (Cluster0) si pymongo y MONGO_URI están disponibles.
    Evita volcar colecciones grandes; solo trae esenciales/estado y búsquedas puntuales.
    """
    out: Dict[str, Any] = {"neurons": [], "agent_status": None, "trazas": []}
    mongo_uri = os.environ.get("MONGO_URI") or os.environ.get("MONGODB_URI")
    if not mongo_uri:
        return out

    try:
        from pymongo import MongoClient
    except ImportError:
        return out

    client = None
    try:
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2500, connectTimeoutMS=2500)

        try:
            st = client["remi"]["agent_status"].find_one({}, {"_id": 0})
            if st:
                out["agent_status"] = mask_sensitive(str(st)[:160])
        except Exception:
            pass

        try:
            docs = list(client["SISTEMA_REMI"]["neuronas_esenciales"].find({}, {"_id": 0}).limit(3))
            for d in docs:
                out["neurons"].append(mask_sensitive(str(d)[:140]))
        except Exception:
            pass

        id_match = re.search(r"\b(PAT[-_A-Z0-9]+|\d{5,})\b", prompt, re.IGNORECASE)
        if id_match or any(k in prompt.lower() for k in ["patrimon", "traza", "catastro", "parcela"]):
            try:
                filtro = {"id_patrimonial": id_match.group(1)} if id_match else {}
                trazas = list(client["remi_memoria"]["trazas_patronales"].find(filtro, {"_id": 0}).limit(2))
                for t in trazas:
                    out["trazas"].append(mask_sensitive(str(t)[:150]))
            except Exception:
                pass

    except Exception:
        pass
    finally:
        if client is not None:
            try:
                client.close()
            except Exception:
                pass

    return out


def build_enriched_prompt(user_prompt: str) -> str:
    sq = query_sqlite_memory(user_prompt)
    mg = query_mongo_memory(user_prompt)

    lines: List[str] = [
        "[CONTEXTO REMI]",
        f"Nucleo: {NUCLEO_ACTIVO_DIR}",
    ]

    if mg.get("agent_status"):
        lines.append(f"Estado Mongo: {mg['agent_status']}")

    if mg.get("neurons"):
        lines.append("Neuronas: " + " | ".join(mg["neurons"][:2]))

    if mg.get("trazas"):
        lines.append("Trazas: " + " | ".join(mg["trazas"][:2]))

    if sq.get("artifacts"):
        art_items = [f"{a['path']} ({a['type']})" for a in sq["artifacts"][:3]]
        lines.append("Artefactos SQLite: " + "; ".join(art_items))

    if sq.get("stream"):
        stream_items = [f"[{s['category']}] {s['content']}" for s in sq["stream"][:3]]
        lines.append("Memoria reciente: " + " // ".join(stream_items))

    lines.extend([
        "[FIN CONTEXTO]",
        f"Pregunta: {user_prompt}"
    ])

    enriched = "\n".join(lines)
    # Tope compacto para mantener ágil qwen2.5:3b en CPU
    return enriched[:850]
