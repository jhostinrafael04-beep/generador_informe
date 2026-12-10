from pathlib import Path
from servidor.motor_local import analizar_imagen_local


def inspeccionar_fotografia(ruta_imagen: Path) -> str:
    if not ruta_imagen.exists():
        return "[Imagen no encontrada en el servidor]"
    return analizar_imagen_local(str(ruta_imagen))
