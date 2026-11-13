from servidor.ollama import generar_texto_llama3

def redactar_conclusiones(tema: str, guia: str, analisis: str) -> str:
    sistema = (
        "Eres un redactor cientifico. Redactas conclusiones precisas, directas y coherentes "
        "con los resultados experimentales obtenidos en el laboratorio."
    )
    prompt = f"""
    Redacta la seccion de CONCLUSIONES para el informe de laboratorio sobre: "{tema}".
    
    Objetivos e instrucciones de la guia:
    {guia if guia else "Concluye sobre el cumplimiento de la practica."}
    
    Resumen del analisis de resultados obtenido:
    {analisis}
    
    Reglas:
    1. Redacta entre 3 y 4 conclusiones claras (pueden ser parrafos breves o vinetas formales).
    2. Cada conclusion debe respaldarse directamente en los resultados analizados y responder a los objetivos de la practica.
    3. No escribas el titulo 'Conclusiones' al inicio.
    """
    return generar_texto_llama3(prompt, sistema, temperatura=0.3)
