from servidor.ollama import generar_texto_llama3
from investigacion.bibliografia import buscar_referencias_academicas

def redactar_marco_teorico(tema: str, guia: str) -> dict:
    referencias = buscar_referencias_academicas(tema, limite=5)
    
    if referencias:
        bloque_refs = "\n".join([f"- {r['cita_apa']}" for r in referencias])
    else:
        bloque_refs = "No se encontraron referencias externas en linea."

    sistema = (
        "Eres un investigador y redactor cientifico. Redactas marcos teoricos rigurosos en espanol "
        "utilizando citas en formato APA dentro del texto (Apellido, Ano)."
    )
    
    prompt = f"""
    Redacta el MARCO TEORICO para un informe de laboratorio sobre el tema: "{tema}".
    
    Conceptos clave solicitados en la guia:
    {guia if guia else "Desarrolla los fundamentos teoricos, leyes y ecuaciones principales del tema."}
    
    Referencias bibliograficas reales obtenidas de internet para citar:
    {bloque_refs}
    
    Instrucciones:
    1. Explica los principios fisicos, quimicos o tecnicos del experimento de forma estructurada.
    2. Integra citas dentro de los parrafos usando UNICAMENTE las referencias reales listadas arriba.
    3. No inventes autores, anos ni enlaces que no esten en la lista.
    4. No escribas el titulo 'Marco Teorico' al inicio, entrega directamente los parrafos.
    """
    
    texto_marco = generar_texto_llama3(prompt, sistema, temperatura=0.3)
    lista_bibliografia = "\n".join([r["cita_apa"] for r in referencias]) if referencias else "Sin referencias externas recuperadas."
    
    return {
        "marco_teorico": texto_marco,
        "bibliografia": lista_bibliografia
    }
