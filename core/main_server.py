# ==============================================================================
# REMI CORE - Main Sovereign Server
# ==============================================================================

import logging
from fastapi import FastAPI
from core.perception_gateway import router as perception_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("remi.server")

app = FastAPI(
    title="REMI Core Sovereign Node",
    version="2.0.0",
    description="Nodo soberano con matriz de percepción y motores híbridos de failover."
)

app.include_router(perception_router)

@app.get("/")
async def root():
    return {
        "status": "online",
        "node": "REMI Core Sovereign Node",
        "version": "2.0.0",
        "perception_gateway": "active"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "engines": {
            "cerebras_cloud": "primary",
            "ollama_local": "fallback"
        }
    }
