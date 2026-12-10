import json
import uuid
import shutil
from datetime import datetime
from pathlib import Path
from fastapi import UploadFile
from core.configuracion import BASE_DIR

BANDEJA_DIR = BASE_DIR / "archivos" / "bandeja_movil"
INDICE_BANDEJA = BANDEJA_DIR / "indice.json"


def _leer_indice() -> list[dict]:
    BANDEJA_DIR.mkdir(parents=True, exist_ok=True)
    if not INDICE_BANDEJA.exists():
        return []
    try:
        with open(INDICE_BANDEJA, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _guardar_indice(items: list[dict]):
    BANDEJA_DIR.mkdir(parents=True, exist_ok=True)
    with open(INDICE_BANDEJA, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)


def guardar_en_bandeja(archivo: UploadFile, categoria: str, nota: str = "", practica: str = "") -> dict:
    BANDEJA_DIR.mkdir(parents=True, exist_ok=True)
    item_id = str(uuid.uuid4())[:8]
    nombre_orig = Path(archivo.filename or f"captura_{item_id}.bin").name
    nombre_guardado = f"{item_id}_{nombre_orig}"
    ruta_destino = BANDEJA_DIR / nombre_guardado

    with open(ruta_destino, "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)

    registro = {
        "id": item_id,
        "nombre": nombre_orig,
        "ruta": str(ruta_destino),
        "categoria": categoria,
        "nota": nota.strip(),
        "practica": practica.strip(),
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    items = _leer_indice()
    items.append(registro)
    _guardar_indice(items)
    return registro


def listar_bandeja() -> list[dict]:
    items = _leer_indice()
    activos = [it for it in items if Path(it.get("ruta", "")).exists()]
    if len(activos) != len(items):
        _guardar_indice(activos)
    return activos


def eliminar_de_bandeja(item_id: str) -> bool:
    items = _leer_indice()
    restantes = []
    eliminado = False
    for it in items:
        if it.get("id") == item_id:
            ruta = Path(it.get("ruta", ""))
            if ruta.exists():
                ruta.unlink(missing_ok=True)
            eliminado = True
        else:
            restantes.append(it)
    _guardar_indice(restantes)
    return eliminado


def vaciar_bandeja():
    for it in _leer_indice():
        ruta = Path(it.get("ruta", ""))
        if ruta.exists():
            ruta.unlink(missing_ok=True)
    _guardar_indice([])
