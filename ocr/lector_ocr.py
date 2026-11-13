from rapidocr_onnxruntime import RapidOCR

_lector = None

def obtener_lector():
    global _lector
    if _lector is None:
        _lector = RapidOCR()
    return _lector

def extraer_texto_imagen(ruta_imagen: str) -> str:
    try:
        lector = obtener_lector()
        resultados, _ = lector(ruta_imagen)
        if not resultados:
            return ""
        # Cada elemento en resultados tiene formato: [caja, texto, confianza]
        lineas = [fila[1] for fila in resultados if len(fila) > 1]
        return "\n".join(lineas).strip()
    except Exception as e:
        return f"[Error al leer texto de la imagen: {e}]"
