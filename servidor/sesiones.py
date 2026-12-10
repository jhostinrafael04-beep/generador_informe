import json
from typing import Optional
from core.configuracion import BASE_DIR

PROYECTOS_DIR = BASE_DIR / "archivos" / "proyectos"
PROYECTOS_DIR.mkdir(parents=True, exist_ok=True)

SESIONES_ACTIVAS: dict[str, dict] = {}
ULTIMO_PROYECTO_ID: Optional[str] = None


def guardar_sesion(proyecto: dict):
    global ULTIMO_PROYECTO_ID
    proyecto_id = proyecto["id"]
    SESIONES_ACTIVAS[proyecto_id] = proyecto
    ULTIMO_PROYECTO_ID = proyecto_id
    PROYECTOS_DIR.mkdir(parents=True, exist_ok=True)
    ruta = PROYECTOS_DIR / f"{proyecto_id}.json"
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(proyecto, f, indent=2, ensure_ascii=False)


def obtener_sesion(proyecto_id: Optional[str] = None) -> Optional[dict]:
    if proyecto_id and proyecto_id in SESIONES_ACTIVAS:
        return SESIONES_ACTIVAS[proyecto_id]
    if proyecto_id:
        ruta = PROYECTOS_DIR / f"{proyecto_id}.json"
        if ruta.exists():
            with open(ruta, "r", encoding="utf-8") as f:
                proy = json.load(f)
            SESIONES_ACTIVAS[proyecto_id] = proy
            return proy
    if ULTIMO_PROYECTO_ID and ULTIMO_PROYECTO_ID in SESIONES_ACTIVAS:
        return SESIONES_ACTIVAS[ULTIMO_PROYECTO_ID]
    return None


def actualizar_seccion_sesion(proyecto_id: str, seccion: str, nuevo_texto: str) -> bool:
    proyecto = obtener_sesion(proyecto_id)
    if not proyecto or seccion not in proyecto["borrador"]:
        return False
    proyecto["borrador"][seccion] = nuevo_texto
    guardar_sesion(proyecto)
    return True
