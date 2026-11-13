from servidor.ollama import generar_texto_llama3

def redactar_analisis(guia: str, datos_tablas: str, ocr_apuntes: str, desc_imagenes: str) -> str:
    sistema = (
        "Eres un analista cientifico experto en redaccion de resultados experimentales de laboratorio. "
        "Redactas en tercera persona, con rigor matematico y objetividad."
    )
    prompt = f"""
    Redacta la seccion de ANALISIS DE RESULTADOS basandote estrictamente en los siguientes datos experimentales:
    
    Instrucciones o preguntas de la guia:
    {guia if guia else "Analiza el comportamiento observado en los datos."}
    
    Datos obtenidos (Excel / Tablas / Texto):
    {datos_tablas if datos_tablas else "Sin tablas digitales adjuntas."}
    
    Lecturas extraidas de apuntes escritos (OCR):
    {ocr_apuntes if ocr_apuntes else "Sin apuntes manuscritos."}
    
    Descripcion visual de los montajes fotograficos:
    {desc_imagenes}
    
    Reglas estrictas:
    1. Interpreta las tendencias, relaciones entre variables y el comportamiento observado en el montaje.
    2. Menciona posibles fuentes de error experimental o incertidumbre en las mediciones.
    3. NO inventes valores numericos ni mediciones que no aparezcan arriba.
    4. Entrega directamente los parrafos redactados sin titulos.
    """
    return generar_texto_llama3(prompt, sistema, temperatura=0.2)
