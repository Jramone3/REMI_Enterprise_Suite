# ==============================================================================
# REMI CORE - Perception Gateway & External Connectivity
# ==============================================================================

import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field

logger = logging.getLogger("remi.perception")
router = APIRouter(prefix="/perception", tags=["Perception Gateway"])

class PerceptionEvent(BaseModel):
    source: str = Field(..., description="Origen del evento (webhook, sensor, nodo externo)")
    event_type: str = Field(..., description="Tipo de señal o evento recibido")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Datos asociados al evento")
    priority: int = Field(default=1, ge=1, le=5, description="Nivel de prioridad (1 baja - 5 crítica)")

async def process_signal_background(event: PerceptionEvent):
    logger.info(f"[PERCEPTION] Procesando señal de [{event.source}] - Tipo: {event.event_type} (Prioridad: {event.priority})")

@router.post("/ingress")
async def receive_external_signal(event: PerceptionEvent, background_tasks: BackgroundTasks):
    try:
        background_tasks.add_task(process_signal_background, event)
        return {
            "status": "success",
            "message": "Señal recibida e inyectada en la matriz de percepción",
            "source": event.source,
            "event_type": event.event_type
        }
    except Exception as e:
        logger.error(f"[ERROR] Falló la recepción de la señal de percepción: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
