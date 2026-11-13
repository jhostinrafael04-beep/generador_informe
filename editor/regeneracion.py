from servidor.ollama import generar_texto_llama3

def regenerar_seccion_especifica(proyecto: dict, seccion: str, instruccion_extra: str = "") -> str:
    tema = proyecto.get("tema", "")
    ctx = proyecto.get("contexto_extraido", {})
    texto_actual = proyecto.get("borrador", {}).get(seccion, "")

    sistema = (
        "Eres un editor cientifico experto en informes de laboratorio. "
        "Reescribes y mejoras secciones academicas en espanol manteniendo rigor tecnico, "
        "tercera persona y voz impersonal, sin inventar datos."
    )

    prompt = f"""
    Reescribe y mejora la seccion '{seccion.upper()}' de un informe de laboratorio sobre: "{tema}".
    
    Borrador anterior de esta seccion:
    {texto_actual}
    
    Indicacion especifica del usuario para esta nueva version:
    {instruccion_extra if instruccion_extra else "Mejora la redaccion, fluidez y claridad cientifica manteniendo los mismos datos."}
    
    Contexto experimental disponible de respaldo:
    - Guia: {ctx.get('guia', '')[:1500]}
    - Datos/Tablas: {ctx.get('datos_tablas', '')[:1500]}
    - Apuntes OCR: {ctx.get('ocr_apuntes', '')[:1000]}
    - Montajes: {ctx.get('descripcion_imagenes', '')[:1000]}
    
    Reglas:
    1. Entrega unicamente los parrafos redactados, sin incluir titulos ni comentarios introductorios.
    2. Respeta estrictamente los datos experimentales reales.
    """

    return generar_texto_llama3(prompt, sistema, temperatura=0.4)
