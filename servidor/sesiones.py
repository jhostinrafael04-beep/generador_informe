from typing import Optional

SESIONES_ACTIVAS: dict[str, dict] = {}
ULTIMO_PROYECTO_ID: Optional[str] = None

def guardar_sesion(proyecto: dict):
    global ULTIMO_PROYECTO_ID
    proyecto_id = proyecto["id"]
    SESIONES_ACTIVAS[proyecto_id] = proyecto
    ULTIMO_PROYECTO_ID = proyecto_id

def obtener_sesion(proyecto_id: Optional[str] = None) -> Optional[dict]:
    if proyecto_id and proyecto_id in SESIONES_ACTIVAS:
        return SESIONES_ACTIVAS[proyecto_id]
    if ULTIMO_PROYECTO_ID and ULTIMO_PROYECTO_ID in SESIONES_ACTIVAS:
        return SESIONES_ACTIVAS[ULTIMO_PROYECTO_ID]
    return None

def actualizar_seccion_sesion(proyecto_id: str, seccion: str, nuevo_texto: str) -> bool:
    proyecto = obtener_sesion(proyecto_id)
    if not proyecto or seccion not in proyecto["borrador"]:
        return False
    proyecto["borrador"][seccion] = nuevo_texto
    return True
