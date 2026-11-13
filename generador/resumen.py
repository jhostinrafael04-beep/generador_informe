from servidor.ollama import generar_texto_llama3

def redactar_resumen(tema: str, guia: str, analisis: str, conclusiones: str) -> str:
    sistema = (
        "Eres un redactor cientifico experto en informes de laboratorio. "
        "Redactas resumenes ejecutivos (abstracts) precisos en espanol, en tercera persona "
        "y en un solo parrafo continuo de entre 120 y 180 palabras."
    )
    prompt = f"""
    Redacta el RESUMEN para un informe de laboratorio titulado: "{tema}".
    
    Objetivo de la practica (Guia):
    {guia[:1000] if guia else "Evaluar experimentalmente los principios del tema."}
    
    Principales resultados analizados:
    {analisis[:1500]}
    
    Conclusiones obtenidas:
    {conclusiones[:1000]}
    
    Reglas:
    1. Estructura el parrafo cubriendo brevemente: objetivo, metodologia aplicada, resultados clave y conclusion principal.
    2. Redactalo en un unico parrafo formal sin vinetas ni titulos.
    """
    return generar_texto_llama3(prompt, sistema, temperatura=0.3)
