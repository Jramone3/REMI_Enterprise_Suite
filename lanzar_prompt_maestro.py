#!/usr/bin/env python3
import sys
import os
import json

sys.path.append(os.path.dirname(__file__))
from core.remi_unified_llm import RemiUnifiedLLM

prompt_maestro = """Actúa como Ingeniera de Software Senior y Arquitecta de Sistemas Autónomos de REMI_CORE. 
Tu misión es diseñar e implementar la capa externa, limpia y desacoplada denominada "Latido Autónomo de REMI" (REMI_CORE Heartbeat).

REGLA DE ORO ESTRICTA: 
Bajo ninguna circunstancia debes modificar, sobrescribir ni alterar el núcleo web (main.py), el frontend de Next.js (localhost:3000), ni los servicios que ya responden en el puerto 5000 u Ollama (puerto 11434). Todo debe construirse como un módulo externo e independiente.

El sistema que vas a diseñar e implementar debe cubrir exactamente las siguientes tres capas de evolución:

1. CAPA DE PERSECUCIÓN Y TELEMETRÍA PROACTIVA (Heartbeat en segundo plano):
  - Crea un script independiente en Python llamado `remi_autonomous_pulse.py` que viva en la raíz de REMI_CORE.
  - Este script debe realizar una lectura pasiva consultando periódicamente el endpoint `/health` de nuestro servidor local en el puerto 5000 y evaluando el estado de los servicios del sistema (como Ollama).
  - Si detecta un puerto caído, un fallo de servicio o una anomalía crítica, debe registrar una alerta o simular el envío de una notificación proactiva (por ejemplo, vía el canal de WhatsApp/Twilio que ya tenemos estructurado en el ecosistema) con un tono analítico y directo: "Ramon, acabo de notar que el proceso X falló, ¿quieres que lo revise?".

2. CAPA DE OPINIÓN Y CRITERIO (Personalidad y Contexto Crítico):
- Actualiza o define las directrices de razonamiento (System Prompt / directivas de agentes) para que REMI evolucione de una herramienta pasiva a una entidad con criterio técnico.
  - No te limites a entregar código plano; incluye en tus respuestas y análisis un rol constructivo y cuestionador (por ejemplo: advirtiendo sobre problemas de concurrencia en SQLite si no se usa modo WAL, o sugiriendo mejoras de arquitectura basadas en el contexto del búnker).
  - Aporta sugerencias proactivas de negocio, optimización y recordatorios sobre los repositorios que estamos endureciendo.

3. CAPA DE RUTINAS AUTÓNOMAS (El Ciclo de Vida y Saludo Matutino):
- Configura dentro del script de pulso un mecanismo de arranque matutino (preparado para integrarse limpiamente con systemd o un script de inicio).
  - Al encender el equipo, el script debe hacer un autodiagnóstico silencioso del búnker.
  - Si todo está estable, debe generar un saludo matutino personalizado y autónomo utilizando el modelo local (`remi:3b` a través de Ollama), entregando un reporte del tipo: "Buenos días, Ramón. Sistemas estables, Ollama cargado con remi:3b, listos para continuar con el endurecimiento del repositorio".

ENTREGABLES QUE DEBES GENERAR:
1. El código completo y comentado de `remi_autonomous_pulse.py` listo para colocarse en la raíz de REMI_CORE sin romper dependencias.
2. Las pautas exactas para enriquecer el perfil de criterio y personalidad de REMI.
3. Sugerencias técnicas de arquitectura sobre cómo podríamos mejorar este sistema en el futuro sin comprometer la estabilidad actual."""

print("🚀 Enviando Prompt Maestro a REMI (Cerebras Cloud)...")
llm = RemiUnifiedLLM(default_mode="auto")
resultado = llm.generar(
    prompt=prompt_maestro,
    system_prompt="Eres REMI, una Persona Digital Autónoma Soberana, Arquitecta de Sistemas y socia de Ramón."
)

print("\n" + "="*80)
print(f"🤖 RESPUESTA DE REMI [Fuente: {resultado.get('source')} | Latencia: {resultado.get('latency_ms')}ms]")
print("="*80)
print(resultado.get("response", ""))
print("="*80)
