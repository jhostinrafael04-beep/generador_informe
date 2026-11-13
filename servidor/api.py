import sys
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core.configuracion import BASE_DIR, inicializar_entorno, validar_agente, registrar_evento
from core.gestor_proyectos import guardar_archivo_subido, crear_estructura_proyecto
from servidor.sesiones import guardar_sesion, obtener_sesion, actualizar_seccion_sesion

from ocr.extractor_texto import procesar_documentos_y_datos
from ocr.lector_ocr import extraer_texto_imagen
from vision.descripcion import procesar_fotos_laboratorio
from generador.resumen import redactar_resumen_bilingue
from generador.introduccion import redactar_introduccion
from generador.marco_teorico import redactar_marco_teorico
from generador.analisis import redactar_analisis
from generador.conclusiones import redactar_conclusiones
from editor.regeneracion import regenerar_seccion_especifica
from exportacion.word import ensamblar_word
from exportacion.pdf import convertir_a_pdf

app = FastAPI(title="Servidor Local Generador de Informes")

@app.on_event("startup")
def al_iniciar():
    inicializar_entorno()

if getattr(sys, 'frozen', False):
    carpeta_web = Path(sys._MEIPASS) / "cliente" / "web"
else:
    carpeta_web = BASE_DIR / "cliente" / "web"
    carpeta_web.mkdir(parents=True, exist_ok=True)

app.mount("/app", StaticFiles(directory=carpeta_web, html=True), name="web")

def verificar_acceso(agente_id: str):
    if agente_id != "cliente-movil-local" and not validar_agente(agente_id):
        registrar_evento(agente_id, "Acceso bloqueado por .panal/permisos.dat")
        raise HTTPException(status_code=403, detail="Agente no autorizado en .panal/")

@app.post("/api/generar-borrador")
async def generar_borrador(
    tema: str = Form(...),
    plantilla: UploadFile = File(...),
    guia: Optional[UploadFile] = File(default=None),
    datos_archivo: Optional[UploadFile] = File(default=None),
    datos_texto_manual: str = Form(default=""),
    fotos_apuntes: list[UploadFile] = File(default=[]),
    fotos_montajes: list[UploadFile] = File(default=[]),
    x_agente_id: str = Header(default="cliente-movil-local")
):
    verificar_acceso(x_agente_id)
    registrar_evento(x_agente_id, f"Iniciando generacion de borrador: {tema}")

    ruta_plantilla = guardar_archivo_subido(plantilla, "plantillas")
    proyecto = crear_estructura_proyecto(tema, ruta_plantilla.name)

    texto_guia = ""
    if guia and guia.filename:
        ruta_guia = guardar_archivo_subido(guia, "documentos")
        texto_guia = procesar_documentos_y_datos(ruta_guia)

    texto_datos = datos_texto_manual
    if datos_archivo and datos_archivo.filename:
        ruta_datos = guardar_archivo_subido(datos_archivo, "documentos")
        texto_datos += "\n" + procesar_documentos_y_datos(ruta_datos)

    ocr_apuntes = []
    for foto in fotos_apuntes:
        if foto.filename:
            ruta_img = guardar_archivo_subido(foto, "imagenes")
            ocr_apuntes.append(extraer_texto_imagen(str(ruta_img)))

    rutas_montajes = []
    for foto in fotos_montajes:
        if foto.filename:
            ruta_img = guardar_archivo_subido(foto, "imagenes")
            rutas_montajes.append(ruta_img)

    desc_montajes, lista_imagenes_doc = procesar_fotos_laboratorio(rutas_montajes)

    proyecto["contexto_extraido"] = {
        "guia": texto_guia,
        "datos_tablas": texto_datos.strip(),
        "ocr_apuntes": "\n".join(ocr_apuntes),
        "descripcion_imagenes": desc_montajes,
        "rutas_imagenes": lista_imagenes_doc
    }

    res_marco = redactar_marco_teorico(tema, texto_guia)
    intro = redactar_introduccion(tema, texto_guia)
    analisis = redactar_analisis(
        texto_guia,
        proyecto["contexto_extraido"]["datos_tablas"],
        proyecto["contexto_extraido"]["ocr_apuntes"],
        desc_montajes
    )
    conclusiones = redactar_conclusiones(tema, texto_guia, analisis)
    res_bilingue = redactar_resumen_bilingue(tema, texto_guia, analisis, conclusiones)

    proyecto["borrador"] = {
        "resumen": res_bilingue["resumen"],
        "palabras_clave": res_bilingue["palabras_clave"],
        "abstract": res_bilingue["abstract"],
        "keywords": res_bilingue["keywords"],
        "introduccion": intro,
        "marco_teorico": res_marco["marco_teorico"],
        "analisis": analisis,
        "conclusiones": conclusiones,
        "bibliografia": res_marco["bibliografia"]
    }

    guardar_sesion(proyecto)
    registrar_evento("sistema", f"Borrador completado para proyecto [{proyecto['id']}]")

    return {"estado": "ok", "proyecto": proyecto}

@app.post("/api/regenerar-seccion")
async def regenerar_seccion(
    proyecto_id: str = Form(...),
    seccion: str = Form(...),
    instruccion_extra: str = Form(default=""),
    x_agente_id: str = Header(default="cliente-movil-local")
):
    verificar_acceso(x_agente_id)
    proyecto = obtener_sesion(proyecto_id)
    if not proyecto:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado en sesion.")

    nuevo_texto = regenerar_seccion_especifica(proyecto, seccion, instruccion_extra)
    actualizar_seccion_sesion(proyecto_id, seccion, nuevo_texto)
    registrar_evento(x_agente_id, f"Seccion '{seccion}' regenerada en proyecto [{proyecto_id}]")

    return {"estado": "ok", "seccion": seccion, "texto": nuevo_texto}

@app.post("/api/exportar")
async def exportar_documento(
    proyecto_id: str = Form(...),
    formato: str = Form(...),
    resumen: str = Form(...),
    palabras_clave: str = Form(...),
    abstract: str = Form(...),
    keywords: str = Form(...),
    introduccion: str = Form(...),
    marco_teorico: str = Form(...),
    analisis: str = Form(...),
    conclusiones: str = Form(...),
    bibliografia: str = Form(...),
    x_agente_id: str = Header(default="cliente-movil-local")
):
    verificar_acceso(x_agente_id)
    proyecto = obtener_sesion(proyecto_id)
    if not proyecto:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")

    ruta_plantilla = BASE_DIR / "archivos" / "plantillas" / proyecto["plantilla"]
    carpeta_salida = BASE_DIR / "archivos" / "exportados"
    nombre_base = f"Informe_{proyecto['id']}"
    ruta_docx = carpeta_salida / f"{nombre_base}.docx"

    contexto_final = {
        "tema": proyecto["tema"],
        "resumen": resumen,
        "palabras_clave": palabras_clave,
        "abstract": abstract,
        "keywords": keywords,
        "introduccion": introduccion,
        "marco_teorico": marco_teorico,
        "analisis": analisis,
        "conclusiones": conclusiones,
        "bibliografia": bibliografia
    }

    ensamblar_word(
        ruta_plantilla=ruta_plantilla,
        ruta_salida=ruta_docx,
        contexto=contexto_final,
        imagenes=proyecto["contexto_extraido"]["rutas_imagenes"]
    )
    registrar_evento(x_agente_id, f"Informe [{proyecto_id}] exportado como {formato.upper()}")

    if formato.lower() == "pdf":
        ruta_pdf = convertir_a_pdf(ruta_docx, carpeta_salida)
        return FileResponse(ruta_pdf, filename=f"{nombre_base}.pdf")

    return FileResponse(ruta_docx, filename=f"{nombre_base}.docx")
