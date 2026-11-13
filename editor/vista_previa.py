def obtener_resumen_borrador(proyecto: dict) -> dict:
    return {
        "id": proyecto.get("id", ""),
        "tema": proyecto.get("tema", ""),
        "plantilla": proyecto.get("plantilla", ""),
        "borrador": proyecto.get("borrador", {}),
        "total_imagenes": len(proyecto.get("contexto_extraido", {}).get("rutas_imagenes", []))
    }
