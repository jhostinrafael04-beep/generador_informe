from pathlib import Path
from vision.moondream import inspeccionar_fotografia

def procesar_fotos_laboratorio(rutas_imagenes: list[Path]) -> tuple[str, list[dict]]:
    if not rutas_imagenes:
        return "No se adjuntaron fotografias de montajes experimentales.", []

    descripciones_texto = []
    lista_para_documento = []

    for indice, ruta in enumerate(rutas_imagenes, start=1):
        desc = inspeccionar_fotografia(ruta)
        etiqueta = f"Figura {indice}: {desc}"
        descripciones_texto.append(etiqueta)
        
        lista_para_documento.append({
            "ruta": str(ruta),
            "descripcion": etiqueta
        })

    return "\n\n".join(descripciones_texto), lista_para_documento
