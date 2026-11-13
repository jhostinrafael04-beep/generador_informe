import requests

def buscar_referencias_academicas(tema: str, limite: int = 5) -> list[dict]:
    url = "https://crossref.org"
    params = {
        "query": tema,
        "rows": limite,
        "select": "title,author,published-print,container-title,DOI"
    }
    headers = {
        "User-Agent": "GeneradorInformesLocal/1.0 (mailto:local@localhost)"
    }
    
    try:
        respuesta = requests.get(url, params=params, headers=headers, timeout=15)
        respuesta.raise_for_status()
        items = respuesta.json().get("message", {}).get("items", [])
    except Exception:
        return []

    referencias = []
    for item in items:
        titulos = item.get("title", [])
        titulo = titulos[0] if titulos else "Sin titulo"
        
        revistas = item.get("container-title", [])
        revista = revistas[0] if revistas else "Publicacion cientifica"
        doi = item.get("DOI", "")
        
        fecha = item.get("published-print", {}).get("date-parts", [[None]])
        anio = str(fecha[0][0]) if fecha and fecha[0] and fecha[0][0] else "s.f."
        
        autores_raw = item.get("author", [])
        autores_lista = []
        for a in autores_raw[:3]:
            apellido = a.get("family", "")
            nombre = a.get("given", "")
            inicial = f"{nombre[0]}." if nombre else ""
            if apellido:
                autores_lista.append(f"{apellido}, {inicial}".strip())
        
        autores_str = ", ".join(autores_lista) if autores_lista else "Autor corporativo"
        if len(autores_raw) > 3:
            autores_str += " et al."

        cita_apa = f"{autores_str} ({anio}). {titulo}. {revista}. https://doi.org{doi}"
        referencias.append({
            "cita_apa": cita_apa,
            "titulo": titulo,
            "anio": anio,
            "autores": autores_str
        })
        
    return referencias
