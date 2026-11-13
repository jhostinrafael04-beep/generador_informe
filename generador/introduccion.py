from servidor.ollama import generar_texto_llama3

def redactar_introduccion(tema: str, guia: str) -> str:
    sistema = (
        "Eres un redactor cientifico experto en informes universitarios de laboratorio. "
        "Escribes en espanol formal, en tercera persona y voz impersonal."
    )
    prompt = f"""
    Redacta la seccion de INTRODUCCION para un informe de laboratorio sobre el tema: "{tema}".
    
    Contexto e instrucciones de la guia de practica:
    {guia if guia else "No se adjunto guia escrita. Basate en los principios fundamentales del tema."}
    
    Reglas:
    1. Presenta el contexto general del fenomeno o practica a estudiar.
    2. Expone brevemente la importancia del experimento y los objetivos principales de la practica.
    3. Redacta entre 2 y 3 parrafos claros y bien enlazados, sin incluir titulos ni encabezados.
    """
    return generar_texto_llama3(prompt, sistema, temperatura=0.3)
