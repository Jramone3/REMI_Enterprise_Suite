# REMI Enterprise Suite

[![REMI Enterprise CI](https://github.com/Jramone3/REMI_Enterprise_Suite/actions/workflows/ci.yml/badge.svg)](https://github.com/Jramone3/REMI_Enterprise_Suite/actions/workflows/ci.yml)
[![Supply-Chain SBOM & Air-Gapped Verification](https://github.com/Jramone3/REMI_Enterprise_Suite/actions/workflows/sbom-supply-chain.yml/badge.svg)](https://github.com/Jramone3/REMI_Enterprise_Suite/actions/workflows/sbom-supply-chain.yml)

[🇪🇸 Español](#español) | [🇬🇧 English](#english)

---

<a name="español"></a>
## 🇪🇸 Español

Framework multi-agente basado en FastAPI, MongoDB y Docker, diseñado para la automatización de procesos backend, auditorías de ciberinteligencia, pasarelas de autenticación y verificación de licencias on-chain.

### 🌐 Ecosistema en Vivo / Live Ecosystem

| Aplicación / App | Descripción / Description | Acceso Directo / Live Link |
| :--- | :--- | :--- |
| **REMI Enterprise Suite** | Vitrina interactiva del motor multi-agente (Render) / Interactive multi-agent showcase | [Abrir Demo / Launch App](https://remi-enterprise-suite.onrender.com/) |
| **REMI-Lite Audit Portable** | Binario autónomo Linux x86_64 para auditoría CVE y SHA-256 (Vercel) / Standalone Linux CVE audit | [Portal & Descarga / Download](https://remi-lite-audit-secure.vercel.app) |

### 🧩 Ecosistema de Repositorios

* **`REMI_IA_Core` (`Jramone3/REMI_IA_Core`):** Núcleo modular, orquestador y matriz de percepción orbital/espacial.
* **`REMI_Enterprise_Clean` (`Jramone3/REMI_Enterprise_Clean`):** Edición saneada, ligera y modular con suite de pruebas y despliegue en contenedores.
* **`REMI_Enterprise_Suite` (`Jramone3/REMI_Enterprise_Suite`):** Suite empresarial con pasarelas de autenticación, verificación on-chain y despliegue en Render/Docker.

## 📂 Estructura del Repositorio

```text
REMI_Enterprise_Suite/
├── .github/workflows/         # Pipelines CI/CD y auditoría automatizada de SBOM
├── auth_gateways/             # Pasarelas de autenticación y validación de tokens
├── core/                      # Motor principal, lifespan y orquestador
├── modules/                   # Módulos especializados de ciberinteligencia y auditoría
├── reports_analytics/         # Generación de reportes B2B y analíticas
├── devops_config/             # Configuración de Docker, Dockerfiles y despliegue
├── sbom/                      # Inventario CycloneDX v1.5 (.cdx.json) y firma GPG (.asc)
├── scripts/                   # Generador determinista de SBOM y verificador air-gapped
├── docs/                      # Dossier técnico de evaluación NLnet (CodeSupply_Fund)
├── tests/                     # Suite completa de pruebas unitarias con pytest
├── SECURITY.md                # Política de seguridad y verificación criptográfica
├── ROADMAP.md                 # Hitos técnicos públicos y entregables NLnet
├── REMI_BUNKER_PUBLIC_KEY.asc # Clave pública GPG maestra (7A477C199278F7F9)
├── requirements.txt           # Dependencias principales del proyecto
└── README.md                  # Documentación principal

```

### ⚙️ Requisitos del Entorno
- **Python** 3.10 o superior
- **Docker** y Docker Compose
- **MongoDB** (instancia local ejecutándose en el puerto `27017` o URI remota)

### 🛠️ Configuración Local y Pruebas

1. **Clonar e instalar dependencias:**
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

2. **Ejecutar la suite de pruebas unitarias con cobertura (mínimo 35%):**
```bash
PYTHONPATH=".:auth_gateways:core" pytest tests/ --cov=auth_gateways --cov-report=term-missing --cov-fail-under=35 -p no:pytest_ethereum
```

### 🐳 Despliegue con Docker

1. **Construir la imagen de producción:**
```bash
docker build -f devops_config/Dockerfile -t remi-enterprise:latest .
```

2. **Ejecutar el contenedor localmente:**
```bash
docker run -d --network host -e MONGO_URI="mongodb://localhost:27017" --name remi-app remi-enterprise:latest
```

3. **Verificar el estado del servicio:**
```bash
curl http://localhost:5000/
```
```

---

<a name="english"></a>
## 🇬🇧 English

Multi-agent framework powered by FastAPI, MongoDB, and Docker, engineered for backend automation, cyber intelligence audits, authentication gateways, and on-chain license verification.

### 🧩 Related Repositories

* **`REMI_IA_Core` (`Jramone3/REMI_IA_Core`):** Modular core, orchestrator, and multi-pillar orbital/spatial perception matrix.
* **`REMI_Enterprise_Clean` (`Jramone3/REMI_Enterprise_Clean`):** Sanitized, lightweight modular edition with automated tests and container deployment.
* **`REMI_Enterprise_Suite` (`Jramone3/REMI_Enterprise_Suite`):** Enterprise suite featuring auth gateways, on-chain license checks, and Render/Docker deployment.

### 📂 Repository Structure

```text
REMI_Enterprise_Suite/
├── .github/workflows/         # CI/CD & automated SBOM supply-chain pipelines
├── auth_gateways/             # Authentication gateways & token validation
├── core/                      # Main engine, lifespan, and orchestrator
├── modules/                   # Cyber intelligence and audit modules
├── reports_analytics/         # B2B reporting and analytics
├── devops_config/             # Docker configurations, Dockerfiles, and deployment
├── sbom/                      # CycloneDX v1.5 SBOM (.cdx.json) & GPG signature (.asc)
├── scripts/                   # Deterministic SBOM generator & air-gapped verifier
├── docs/                      # NLnet technical evaluation dossier (CodeSupply_Fund)
├── tests/                     # Unit testing suite with pytest
├── SECURITY.md                # Security policy & cryptographic verification protocol
├── ROADMAP.md                 # Public engineering milestones & NLnet deliverables
├── REMI_BUNKER_PUBLIC_KEY.asc # Master GPG public key (7A477C199278F7F9)
├── requirements.txt           # Project main dependencies
└── README.md                  # Main documentation
```

### ⚙️ Environment Requirements

- **Python** 3.10 or higher
- **Docker** & Docker Compose
- **MongoDB** (local instance running on port `27017` or remote URI)

### 🛠️ Local Setup & Testing

1. **Clone and install dependencies:**

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

2. **Run unit tests with coverage (minimum 35% threshold):**

```bash
PYTHONPATH=".:auth_gateways:core" pytest tests/ --cov=auth_gateways --cov-report=term-missing --cov-fail-under=35 -p no:pytest_ethereum
```
---

### 🐳 Docker Deployment

1. **Build the production image:**

```bash 
docker build -f devops_config/Dockerfile -t remi-enterprise:latest .

```
2. **Run the container locally:**

```bash
docker run -d --network host -e MONGO_URI="mongodb://localhost:27017" --name remi-app remi-enterprise:latest

```
3. **Verify service health:**

```bash
curl http://localhost:5000/
```

```
---

## 🔐 Supply-Chain Security, CycloneDX SBOM & Air-Gapped Verification

This repository implements deterministic software supply-chain verification aligned with **NLnet (`CodeSupply_Fund 2026-11-0db`)** standards.

| Artifact | Purpose | Reference |
| :--- | :--- | :--- |
| **`REMI_BUNKER_PUBLIC_KEY.asc`** | Master signing key (`7A477C199278F7F9`) | [GPG Identity](./REMI_BUNKER_PUBLIC_KEY.asc) |
| **`SECURITY.md`** | Vulnerability disclosure process | [Security Policy](./SECURITY.md) |
| **CycloneDX SBOM** | Deterministic dependency inventory | [`sbom/remi-enterprise-suite-sbom.cdx.json`](./sbom/remi-enterprise-suite-sbom.cdx.json) ([`.asc`](./sbom/remi-enterprise-suite-sbom.cdx.json.asc)) |
| **`verify_airgapped_bundle.sh`** | Offline verification | [`scripts/verify_airgapped_bundle.sh`](./scripts/verify_airgapped_bundle.sh) |
| **`ROADMAP.md`** | Deliverable roadmap | [Engineering milestones](./ROADMAP.md) |
| **`NLNET_TECHNICAL_DOSSIER.md`** | Technical dossier | [`docs/NLNET_TECHNICAL_DOSSIER.md`](./docs/NLNET_TECHNICAL_DOSSIER.md) |

### One-Command Offline Integrity Check

```bash

bash scripts/verify_airgapped_bundle.sh

gpg --import REMI_BUNKER_PUBLIC_KEY.asc

gpg --verify \
  sbom/remi-enterprise-suite-sbom.cdx.json.asc \
  sbom/remi-enterprise-suite-sbom.cdx.json

```

## 🚀 CI/CD & Code Quality

Automated continuous integration via GitHub Actions executing syntax validation, unit testing with pytest-cov, and containerized integration checks.

---

Arquitecto y mantenedor: **Jramonrivasg** (`Jramone3`) · Nodo: `ramon-desktop` (Aragua, Venezuela).
