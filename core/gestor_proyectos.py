import shutil
import uuid
from pathlib import Path
from fastapi import UploadFile
from core.configuracion import BASE_DIR, registrar_evento


def guardar_archivo_subido(archivo: UploadFile, subcarpeta: str) -> Path:
    destino_dir = BASE_DIR / "archivos" / subcarpeta
    destino_dir.mkdir(parents=True, exist_ok=True)
    nombre_limpio = Path(archivo.filename).name
    ruta_destino = destino_dir / nombre_limpio
    with open(ruta_destino, "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)
    return ruta_destino


def crear_estructura_proyecto(tema: str, nombre_plantilla: str) -> dict:
    proyecto_id = str(uuid.uuid4())[:8]
    registrar_evento("gestor_proyectos", f"Nuevo proyecto creado [{proyecto_id}]: {tema}")
    return {
        "id": proyecto_id,
        "tema": tema,
        "plantilla": nombre_plantilla,
        "contexto_extraido": {
            "guia": "",
            "datos_tablas": "",
            "ocr_apuntes": "",
            "descripcion_imagenes": "",
            "rutas_imagenes": [],
            "rutas_graficas": []
        },
        "borrador": {
            "resumen": "",
            "palabras_clave": "",
            "abstract": "",
            "keywords": "",
            "introduccion": "",
            "marco_teorico": "",
            "desarrollo_experimental": "",
            "analisis": "",
            "conclusiones": "",
            "preguntas_guia": "",
            "bibliografia": ""
        }
    }
