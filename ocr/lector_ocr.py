import easyocr

_lector = None

def obtener_lector():
    global _lector
    if _lector is None:
        _lector = easyocr.Reader(['es', 'en'], gpu=False)
    return _lector

def extraer_texto_imagen(ruta_imagen: str) -> str:
    try:
        lector = obtener_lector()
        resultados = lector.readtext(ruta_imagen, detail=0)
        return "\n".join(resultados).strip()
    except Exception as e:
        return f"[Error al leer texto de la imagen: {e}]"
