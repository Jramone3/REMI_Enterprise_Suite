#!/usr/bin/env python3
"""
CycloneDX v1.7 SBOM generator for REMI_IA_Core using sbom4python + REMI metadata enrichment.
"""
import hashlib
import importlib.metadata as md
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_SBOM = ROOT / "sbom" / "remi-enterprise-suite-sbom.cdx.json"
REQ_FILE = ROOT / "requirements.txt"

META_COMPONENT = {
    "type": "application",
    "bom-ref": "remi-enterprise-suite@1.1.0",
    "name": "remi-enterprise-suite",
    "version": "1.1.0",
    "licenses": [{"license": {"id": "MIT"}}],
    "purl": "pkg:github/Jramone3/REMI_Enterprise_Suite@v1.1.0",
}

REMI_METADATA_PROPERTIES = [
    {"name": "nlnet:grant-application", "value": "2026-11-0db (CodeSupply_Fund)"},
    {"name": "security:gpg-key-id", "value": "7A477C199278F7F9"},
    {"name": "security:gpg-fingerprint", "value": "8A361E6E1ACA4077898B9B5A7A477C199278F7F9"},
    {"name": "architecture:mode", "value": "sovereign-local-first-airgapped"},
]


FALLBACK_META = {
    "ollama": {"license": "MIT", "supplier": "Ollama contributors"},
    "gtts": {"license": "MIT", "supplier": "Pierre Nicolas Durette"},
    "mongomock": {"license": "BSD-3-Clause", "supplier": "mongomock contributors"},
    "motor": {"license": "Apache-2.0", "supplier": "MongoDB, Inc."},
    "pygithub": {"license": "LGPL-3.0-or-later", "supplier": "PyGithub contributors"},
    "pyjwt": {"license": "MIT", "supplier": "José Padilla"},
    "streamlit": {"license": "Apache-2.0", "supplier": "Streamlit Inc."},
    "stripe": {"license": "MIT", "supplier": "Stripe, Inc."},
    "twilio": {"license": "MIT", "supplier": "Twilio"},
    "web3": {"license": "MIT", "supplier": "The Ethereum Foundation"},
}


def existing_component_versions(sbom_path: Path) -> dict[str, str]:
    versions: dict[str, str] = {}
    if not sbom_path.exists():
        return versions
    try:
        data = json.loads(sbom_path.read_text(encoding="utf-8"))
    except Exception:
        return versions
    for comp in data.get("components", []):
        if isinstance(comp, dict):
            name = str(comp.get("name", "")).strip().lower()
            ver = str(comp.get("version", "")).strip()
            if name and ver:
                versions[name] = ver
    return versions


def pinned_versions(path: Path) -> dict[str, str]:
    versions: dict[str, str] = {}
    if not path.exists():
        return versions
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-r"):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?\s*==\s*([^\s;#]+)", line)
        if m:
            versions[m.group(1).lower()] = m.group(2).strip()
    return versions


def parse_constraints(path: Path) -> dict[str, str]:
    constraints: dict[str, str] = {}
    if not path.exists():
        return constraints
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-r"):
            continue
        match = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?(.*)$", line)
        if match:
            name = match.group(1).lower()
            spec = match.group(2).strip() or "*"
            constraints[name] = spec
    return constraints


def _resolve_sbom4python_cmd() -> list[str]:
    for cand in (
        shutil.which("sbom4python"),
        str(Path(sys.executable).resolve().parent / "sbom4python"),
        str(Path.home() / ".local" / "bin" / "sbom4python"),
    ):
        if cand and Path(cand).exists():
            return [cand]
    return [sys.executable, "-m", "sbom4python.cli"]


def run_sbom4python(req_file: Path) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        cmd = _resolve_sbom4python_cmd() + [
            "--sbom", "cyclonedx",
            "--format", "json",
            "-r", str(req_file),
            "-o", str(tmp_path),
        ]
        subprocess.run(cmd, check=True)
        return json.loads(tmp_path.read_text(encoding="utf-8"))
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def _merge_existing_component_metadata(sbom: dict, existing_sbom: dict) -> None:
    ex_by_name = {
        c.get("name", "").lower(): c
        for c in existing_sbom.get("components", [])
        if isinstance(c, dict) and c.get("name")
    }
    for comp in sbom.get("components", []):
        if not isinstance(comp, dict):
            continue
        prev = ex_by_name.get(comp.get("name", "").lower())
        if not prev:
            continue
        for field in ("supplier", "description", "cpe"):
            if prev.get(field):
                comp[field] = prev[field]
        if prev.get("licenses"):
            comp["licenses"] = prev["licenses"]
        if prev.get("externalReferences"):
            cur_refs = comp.get("externalReferences") or []
            seen = {(r.get("type"), r.get("url")) for r in cur_refs if isinstance(r, dict)}
            merged = list(prev["externalReferences"])
            for r in cur_refs:
                if isinstance(r, dict) and (r.get("type"), r.get("url")) not in seen:
                    merged.append(r)
            comp["externalReferences"] = merged



def enrich_sbom(sbom: dict, constraints: dict[str, str], pins: dict[str, str] | None = None, existing_vers: dict[str, str] | None = None, existing_sbom: dict | None = None) -> dict:
    pins = pins or {}
    existing_vers = existing_vers or {}
    existing_sbom = existing_sbom or {}
    _merge_existing_component_metadata(sbom, existing_sbom)
    sbom["bomFormat"] = "CycloneDX"
    sbom["specVersion"] = "1.7"
    sbom["$schema"] = "http://cyclonedx.org/schema/bom-1.7.schema.json"

    meta = sbom.setdefault("metadata", {})
    if existing_sbom.get("serialNumber") and not sbom.get("serialNumber"):
        sbom["serialNumber"] = existing_sbom["serialNumber"]
    elif existing_sbom.get("serialNumber"):
        sbom["serialNumber"] = existing_sbom["serialNumber"]
    ex_ts = existing_sbom.get("metadata", {}).get("timestamp")
    if ex_ts:
        meta["timestamp"] = ex_ts
    meta["component"] = META_COMPONENT
    existing_props = {p.get("name"): p for p in meta.get("properties", []) if isinstance(p, dict)}
    for prop in REMI_METADATA_PROPERTIES:
        existing_props[prop["name"]] = prop
    meta["properties"] = list(existing_props.values())

    for comp in sbom.get("components", []):
        raw_name = comp.get("name", "")
        norm_name = raw_name.lower()
        if not comp.get("version") and raw_name:
            try:
                comp["version"] = md.version(raw_name)
            except md.PackageNotFoundError:
                if norm_name in pins:
                    comp["version"] = pins[norm_name]
                elif norm_name in existing_vers:
                    comp["version"] = existing_vers[norm_name]
        if comp.get("version") and comp.get("purl") and "@" not in comp["purl"]:
            comp["purl"] = f"{comp['purl']}@{comp['version']}"
        for occ in comp.get("evidence", {}).get("occurrences", []):
            if isinstance(occ, dict) and isinstance(occ.get("location"), str):
                if occ["location"].endswith("/requirements.txt") or occ["location"] == "requirements.txt":
                    occ["location"] = "requirements.txt"

        fb = FALLBACK_META.get(norm_name)
        if fb:
            if not comp.get("licenses"):
                comp["licenses"] = [{"license": {"id": fb["license"], "acknowledgement": "declared"}}]
            if not comp.get("supplier"):
                comp["supplier"] = {"name": fb["supplier"]}

        c_props = [
            p for p in comp.get("properties", [])
            if isinstance(p, dict)
            and not p.get("name", "").startswith("remi:")
            and p.get("name") != "python_version"
        ]
        c_props.append({"name": "remi:source-manifest", "value": "requirements.txt"})
        c_props.append({"name": "remi:constraint", "value": constraints.get(norm_name, "*")})
        comp["properties"] = c_props

    return sbom



def _strip_volatile_component_fields(comp: dict) -> None:
    comp.pop("hashes", None)
    props = comp.get("properties")
    if isinstance(props, list):
        comp["properties"] = [
            pr for pr in props
            if not (isinstance(pr, dict) and pr.get("name") == "License Comments")
        ]


def _canonicalize_sbom(sbom: dict) -> dict:
    components = sbom.get("components")
    if isinstance(components, list):
        for comp in components:
            if not isinstance(comp, dict):
                continue
            _strip_volatile_component_fields(comp)
            if isinstance(comp.get("properties"), list):
                comp["properties"] = sorted(
                    [p for p in comp["properties"] if isinstance(p, dict)],
                    key=lambda p: (str(p.get("name", "")), str(p.get("value", ""))),
                )
            if isinstance(comp.get("externalReferences"), list):
                comp["externalReferences"] = sorted(
                    [r for r in comp["externalReferences"] if isinstance(r, dict)],
                    key=lambda r: (str(r.get("type", "")), str(r.get("url", ""))),
                )
        sbom["components"] = sorted(
            [c for c in components if isinstance(c, dict)],
            key=lambda c: (
                str(c.get("name", "")).lower(),
                str(c.get("version", "")),
                str(c.get("bom-ref", "")),
            ),
        )
    meta = sbom.get("metadata")
    if isinstance(meta, dict) and isinstance(meta.get("properties"), list):
        meta["properties"] = sorted(
            [p for p in meta["properties"] if isinstance(p, dict)],
            key=lambda p: (str(p.get("name", "")), str(p.get("value", ""))),
        )
    return sbom


def main() -> None:
    OUT_SBOM.parent.mkdir(parents=True, exist_ok=True)
    existing_sbom = json.loads(OUT_SBOM.read_text(encoding="utf-8")) if OUT_SBOM.exists() else {}
    existing_vers = existing_component_versions(OUT_SBOM)
    constraints = parse_constraints(REQ_FILE)
    pins = pinned_versions(REQ_FILE)
    sbom = run_sbom4python(REQ_FILE)
    sbom = enrich_sbom(sbom, constraints, pins, existing_vers, existing_sbom)
    sbom = _canonicalize_sbom(sbom)
    payload = json.dumps(sbom, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    OUT_SBOM.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    print(f"[OK] Generated {OUT_SBOM.relative_to(ROOT)} (specVersion={sbom.get('specVersion')}, components={len(sbom.get('components', []))})")
    print(f"[OK] SHA256: {digest}")


if __name__ == "__main__":
    main()
