#!/usr/bin/env bash
# ==============================================================================
# REMI Enterprise Clean - Script de Arranque Matutino Automatizado
# Configura el entorno virtual, instala dependencias e inicia el núcleo REPL.
# ==============================================================================
set -e

echo "=============================================================================="
echo " 🌅 INICIALIZANDO REMI ENTERPRISE CLEAN - NODO SOBERANO"
echo "=============================================================================="

# Directorio base
BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$BASE_DIR"

# Verificar entorno virtual local
if [ ! -d ".venv" ]; then
    echo "📦 Creando entorno virtual Python (.venv)..."
    python3 -m venv .venv
fi

echo "⚙️ Activando entorno virtual e instalando dependencias..."
source .venv/bin/activate
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
if [ -f "requirements-dev.txt" ]; then
    pip install -r requirements-dev.txt --quiet
fi

# Configurar PYTHONPATH para resolución limpia de módulos
export PYTHONPATH="$BASE_DIR"

echo "✅ Entorno listo y dependencias sincronizadas."
echo "------------------------------------------------------------------------------"
echo "🚀 Lanzando el núcleo interactivo REPL de REMI..."
python3 core/remi_orchestrator.py
