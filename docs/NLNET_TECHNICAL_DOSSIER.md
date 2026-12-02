# NLnet Technical Evaluation Dossier (`CodeSupply_Fund 2026-11-0db`)

## 1. Executive Summary
- **Project:** REMI Sovereign Local-First Multi-Agent Ecosystem (`REMI_IA_Core`, `REMI_Enterprise_Clean`, `REMI_Enterprise_Suite`)
- **Application Reference:** `2026-11-0db` (`CodeSupply_Fund`, €25,000)
- **Lead Architect:** Jesus Ramon Rivas Garcia (`Jramone3` / `jramonrivasg`)
- **Signing Identity:** `REMI Bunker System (Core Security & Auditing Identity) <remi.bunker.sys@proton.me>` (`7A477C199278F7F9`)

## 2. Deliverable-to-Repository Evidence Matrix

| Proposal Objective | Concrete Implementation | Verification Command / Reference |
| :--- | :--- | :--- |
| **Cryptographic Provenance** | Signed Git tags (`v1.0.0`, `v1.1.0`), signed tarballs, and `SHA256SUMS.asc` | `gpg --verify SHA256SUMS.asc` |
| **Deterministic SBOM** | Zero-dependency Python generator (`scripts/generate_sbom.py`) emitting CycloneDX v1.5 JSON + `.asc` signature | `python3 scripts/generate_sbom.py` |
| **Air-Gapped Auditability** | Offline verification script (`scripts/verify_airgapped_bundle.sh`) + GitHub Actions CI enforcement | `bash scripts/verify_airgapped_bundle.sh` |
| **Dependency Hygiene** | Zero open critical/high Dependabot alerts across ecosystem manifests | `.github/workflows/sbom-supply-chain.yml` |
| **Modular Automated Testing** | 33 unit tests with `79.27%` coverage in `REMI_Enterprise_Clean` (exceeding 74% gate) | `pytest --cov` |

## 3. Proposed MoU Milestone Breakdown (€25,000)

1. **M1 (€5,000) — Cryptographic Supply-Chain & CycloneDX SBOM Baseline:** Signed releases, GPG public key distribution, `SECURITY.md`, deterministic CycloneDX 1.5 SBOM, and automated CI verification.
2. **M2 (€7,500) — Air-Gapped Container & Offline Model Bundle:** Multi-stage reproducible container builds with pinned digests and zero-network Ollama (`remi:3b` / `qwen2.5:3b`) bootstrap archives.
3. **M3 (€7,500) — Legacy x86_64 Hardware Profiling & >85% Integration Coverage:** Automated memory/CPU telemetry on constrained nodes (<=8 GB RAM, CPU-only) and expanded MCP/FastAPI test suites.
4. **M4 (€5,000) — Bilingual Developer Documentation & Reproducible Deployment Templates:** Full English/Spanish quickstart guides, OpenAPI specs, and reference templates for independent researchers.
