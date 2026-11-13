from pathlib import Path
from servidor.ollama import analizar_imagen_moondream

def inspeccionar_fotografia(ruta_imagen: Path) -> str:
    if not ruta_imagen.exists():
        return "[Imagen no encontrada en el servidor]"
    return analizar_imagen_moondream(str(ruta_imagen))
