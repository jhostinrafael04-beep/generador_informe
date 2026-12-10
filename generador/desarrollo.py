from servidor.motor_local import generar_texto_local


def redactar_desarrollo_y_preguntas(tema: str, guia: str, datos_tablas: str, desc_imagenes: str) -> dict:
    sistema = (
        "Eres un profesor universitario de laboratorio. Redactas el procedimiento experimental "
        "en voz impersonal y respondes con rigor las preguntas de la guia usando los datos reales."
    )
    prompt = f"""
    Practica: "{tema}"
    Guia de laboratorio: {guia[:2200] if guia else "Sin guia adjunta."}
    Datos obtenidos: {datos_tablas[:1200] if datos_tablas else "Sin tablas adjuntas."}
    Montajes observados: {desc_imagenes[:800]}

    Entrega exactamente dos bloques separados por estas etiquetas:

    [DESARROLLO]
    (Lista de equipos/materiales y pasos del montaje y toma de datos en tercera persona)

    [PREGUNTAS]
    (Si la guia contiene preguntas o cuestionario, respondelas numeradas una por una; si no hay preguntas, escribe 'Sin cuestionario en la guia.')
    """
    resp = generar_texto_local(prompt, sistema, temperatura=0.25)
    desarrollo = resp
    preguntas = ""
    if "[DESARROLLO]" in resp:
        parte = resp.split("[DESARROLLO]", 1)[1]
        if "[PREGUNTAS]" in parte:
            desarrollo, preguntas = parte.split("[PREGUNTAS]", 1)
        else:
            desarrollo = parte
    return {"desarrollo_experimental": desarrollo.strip(), "preguntas_guia": preguntas.strip()}
