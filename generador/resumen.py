import json
from servidor.ollama import generar_texto_llama3

def redactar_resumen_bilingue(tema: str, guia: str, analisis: str, conclusiones: str) -> dict:
    sistema = (
        "Eres un editor cientifico bilingue experto en informes de laboratorio. "
        "Redactas resumenes ejecutivos en espanol (Resumen y Palabras clave) y en ingles academico "
        "(Abstract y Keywords) con total precision tecnica."
    )
    prompt = f"""
    Con base en la siguiente informacion de una practica de laboratorio titulada "{tema}":
    
    Guia/Objetivo: {guia[:1000] if guia else "Evaluar experimentalmente los principios del tema."}
    Resultados clave: {analisis[:1500]}
    Conclusiones: {conclusiones[:1000]}
    
    Genera exactamente los siguientes 4 elementos separados por las etiquetas indicadas:
    
    [RESUMEN]
    (Un solo parrafo formal en espanol de 120 a 160 palabras con objetivo, metodo, resultados y conclusion)
    
    [PALABRAS_CLAVE]
    (4 a 5 palabras o terminos clave en espanol separados por comas, terminados en punto)
    
    [ABSTRACT]
    (Traduccion fiel al ingles academico del resumen anterior en un solo parrafo)
    
    [KEYWORDS]
    (Traduccion fiel al ingles de las palabras clave separadas por comas, terminadas en punto)
    """
    respuesta = generar_texto_llama3(prompt, sistema, temperatura=0.3)
    
    def extraer_bloque(texto: str, inicio: str, fin: str = None) -> str:
        if inicio not in texto:
            return ""
        parte = texto.split(inicio, 1)[1]
        if fin and fin in parte:
            parte = parte.split(fin, 1)[0]
        return parte.strip()

    resumen = extraer_bloque(respuesta, "[RESUMEN]", "[PALABRAS_CLAVE]")
    palabras_clave = extraer_bloque(respuesta, "[PALABRAS_CLAVE]", "[ABSTRACT]")
    abstract = extraer_bloque(respuesta, "[ABSTRACT]", "[KEYWORDS]")
    keywords = extraer_bloque(respuesta, "[KEYWORDS]")

    return {
        "resumen": resumen if resumen else respuesta,
        "palabras_clave": palabras_clave,
        "abstract": abstract,
        "keywords": keywords
    }
