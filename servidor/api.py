import sys
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from core.configuracion import BASE_DIR, inicializar_entorno, registrar_evento, validar_agente
from core.gestor_proyectos import crear_estructura_proyecto, guardar_archivo_subido
from core.tunel import generar_qr_png_bytes, obtener_pin, obtener_url_publica
from servidor.sesiones import actualizar_seccion_sesion, guardar_sesion, obtener_sesion
from ocr.extractor_texto import procesar_documentos_y_datos
from ocr.lector_ocr import extraer_texto_imagen
from vision.descripcion import procesar_fotos_laboratorio
from vision.video import procesar_video_laboratorio
from generador.resumen import redactar_resumen_bilingue
from generador.introduccion import redactar_introduccion
from generador.marco_teorico import redactar_marco_teorico
from generador.desarrollo import redactar_desarrollo_y_preguntas
from generador.analisis import redactar_analisis
from generador.graficas import detectar_y_generar_graficas
from generador.conclusiones import redactar_conclusiones
from editor.regeneracion import regenerar_seccion_especifica
from exportacion.word import ensamblar_word
from exportacion.pdf import convertir_a_pdf
from exportacion.drive import subir_informe_a_drive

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


@app.get("/")
def raiz():
    return RedirectResponse(url="/app")


def verificar_acceso(agente_id: str, pin_cliente: str = ""):
    if agente_id != "cliente-movil-local" and not validar_agente(agente_id):
        registrar_evento(agente_id, "Acceso bloqueado por .panal/permisos.dat")
        raise HTTPException(status_code=403, detail="Agente no autorizado en .panal/")
    if obtener_url_publica() and pin_cliente and pin_cliente != obtener_pin():
        raise HTTPException(status_code=403, detail="PIN de acceso movil incorrecto.")


@app.get("/api/qr-movil")
def qr_movil(url: str = Query(...)):
    return Response(content=generar_qr_png_bytes(url), media_type="image/png")


@app.post("/api/generar-borrador")
async def generar_borrador(
    tema: str = Form(...),
    plantilla: UploadFile = File(...),
    guia: Optional[UploadFile] = File(default=None),
    guia_texto: str = Form(default=""),
    datos_archivo: Optional[UploadFile] = File(default=None),
    datos_texto_manual: str = Form(default=""),
    modo_graficas: str = Form(default="auto"),
    fotos_apuntes: list[UploadFile] = File(default=[]),
    fotos_montajes: list[UploadFile] = File(default=[]),
    videos: list[UploadFile] = File(default=[]),
    x_agente_id: str = Header(default="cliente-movil-local"),
    x_pin_acceso: str = Header(default=""),
):
    verificar_acceso(x_agente_id, x_pin_acceso)
    registrar_evento(x_agente_id, f"Iniciando generacion de borrador: {tema}")
    ruta_plantilla = guardar_archivo_subido(plantilla, "plantillas")
    proyecto = crear_estructura_proyecto(tema, ruta_plantilla.name)

    texto_guia = guia_texto.strip()
    if guia and guia.filename:
        ruta_guia = guardar_archivo_subido(guia, "documentos")
        texto_guia = (texto_guia + "\n" + procesar_documentos_y_datos(ruta_guia)).strip()

    texto_datos = datos_texto_manual.strip()
    if datos_archivo and datos_archivo.filename:
        ruta_datos = guardar_archivo_subido(datos_archivo, "documentos")
        texto_datos = (texto_datos + "\n" + procesar_documentos_y_datos(ruta_datos)).strip()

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

    carpeta_frames = BASE_DIR / "archivos" / "imagenes"
    for vid in videos:
        if vid.filename:
            ruta_vid = guardar_archivo_subido(vid, "documentos")
            frames, ocr_vid = procesar_video_laboratorio(ruta_vid, carpeta_frames)
            rutas_montajes.extend(frames)
            if ocr_vid:
                ocr_apuntes.append(ocr_vid)

    desc_montajes, lista_imagenes_doc = procesar_fotos_laboratorio(rutas_montajes)
    ocr_combinado = "\n".join(ocr_apuntes)

    carpeta_graficas = BASE_DIR / "archivos" / "imagenes" / f"graficas_{proyecto['id']}"
    lista_graficas_doc = detectar_y_generar_graficas(
        guia=texto_guia,
        datos_tablas=texto_datos,
        ocr_apuntes=ocr_combinado,
        carpeta_salida=carpeta_graficas,
        modo_graficas=modo_graficas,
    )

    proyecto["contexto_extraido"] = {
        "guia": texto_guia,
        "datos_tablas": texto_datos,
        "ocr_apuntes": ocr_combinado,
        "descripcion_imagenes": desc_montajes,
        "rutas_imagenes": lista_imagenes_doc,
        "rutas_graficas": lista_graficas_doc,
    }

    res_marco = redactar_marco_teorico(tema, texto_guia)
    intro = redactar_introduccion(tema, texto_guia)
    res_desarrollo = redactar_desarrollo_y_preguntas(tema, texto_guia, texto_datos, desc_montajes)
    analisis = redactar_analisis(texto_guia, texto_datos, ocr_combinado, desc_montajes)
    conclusiones = redactar_conclusiones(tema, texto_guia, analisis)
    res_bilingue = redactar_resumen_bilingue(tema, texto_guia, analisis, conclusiones)

    proyecto["borrador"] = {
        "resumen": res_bilingue["resumen"],
        "palabras_clave": res_bilingue["palabras_clave"],
        "abstract": res_bilingue["abstract"],
        "keywords": res_bilingue["keywords"],
        "introduccion": intro,
        "marco_teorico": res_marco["marco_teorico"],
        "desarrollo_experimental": res_desarrollo["desarrollo_experimental"],
        "analisis": analisis,
        "conclusiones": conclusiones,
        "preguntas_guia": res_desarrollo["preguntas_guia"],
        "bibliografia": res_marco["bibliografia"],
    }

    guardar_sesion(proyecto)
    return {"estado": "ok", "proyecto": proyecto}


@app.post("/api/regenerar-seccion")
async def regenerar_seccion(
    proyecto_id: str = Form(...),
    seccion: str = Form(...),
    instruccion_extra: str = Form(default=""),
    x_agente_id: str = Header(default="cliente-movil-local"),
):
    verificar_acceso(x_agente_id)
    proyecto = obtener_sesion(proyecto_id)
    if not proyecto:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado en sesion.")
    nuevo_texto = regenerar_seccion_especifica(proyecto, seccion, instruccion_extra)
    actualizar_seccion_sesion(proyecto_id, seccion, nuevo_texto)
    return {"estado": "ok", "seccion": seccion, "texto": nuevo_texto}


def _construir_archivo_final(
    proyecto: dict, formato: str, resumen: str, palabras_clave: str, abstract: str,
    keywords: str, introduccion: str, marco_teorico: str, desarrollo_experimental: str,
    analisis: str, conclusiones: str, preguntas_guia: str, bibliografia: str
) -> tuple[Path, str]:
    ruta_plantilla = BASE_DIR / "archivos" / "plantillas" / proyecto["plantilla"]
    carpeta_salida = BASE_DIR / "archivos" / "exportados"
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    nombre_base = f"Informe_{proyecto['id']}"
    ruta_docx = carpeta_salida / f"{nombre_base}.docx"

    contexto_final = {
        "tema": proyecto["tema"], "resumen": resumen, "palabras_clave": palabras_clave,
        "abstract": abstract, "keywords": keywords, "introduccion": introduccion,
        "marco_teorico": marco_teorico, "desarrollo_experimental": desarrollo_experimental,
        "analisis": analisis, "conclusiones": conclusiones, "preguntas_guia": preguntas_guia,
        "bibliografia": bibliografia,
    }

    ensamblar_word(
        ruta_plantilla=ruta_plantilla,
        ruta_salida=ruta_docx,
        contexto=contexto_final,
        imagenes=proyecto["contexto_extraido"].get("rutas_imagenes", []),
        graficas=proyecto["contexto_extraido"].get("rutas_graficas", []),
    )
    if formato.lower() == "pdf":
        return convertir_a_pdf(ruta_docx, carpeta_salida), f"{nombre_base}.pdf"
    return ruta_docx, f"{nombre_base}.docx"


@app.post("/api/exportar")
async def exportar_documento(
    proyecto_id: str = Form(...), formato: str = Form(...), resumen: str = Form(...),
    palabras_clave: str = Form(...), abstract: str = Form(...), keywords: str = Form(...),
    introduccion: str = Form(...), marco_teorico: str = Form(...),
    desarrollo_experimental: str = Form(default=""), analisis: str = Form(...),
    conclusiones: str = Form(...), preguntas_guia: str = Form(default=""),
    bibliografia: str = Form(...), x_agente_id: str = Header(default="cliente-movil-local"),
):
    verificar_acceso(x_agente_id)
    proyecto = obtener_sesion(proyecto_id)
    if not proyecto:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    try:
        ruta_final, nombre_descarga = _construir_archivo_final(
            proyecto, formato, resumen, palabras_clave, abstract, keywords,
            introduccion, marco_teorico, desarrollo_experimental, analisis,
            conclusiones, preguntas_guia, bibliografia
        )
    except RuntimeError as err:
        raise HTTPException(status_code=400, detail=str(err))
    return FileResponse(ruta_final, filename=nombre_descarga)


@app.post("/api/guardar-drive")
async def guardar_en_drive(
    proyecto_id: str = Form(...), formato: str = Form(default="pdf"),
    carpeta_drive: str = Form(default="Informes de Laboratorio"),
    resumen: str = Form(...), palabras_clave: str = Form(...), abstract: str = Form(...),
    keywords: str = Form(...), introduccion: str = Form(...), marco_teorico: str = Form(...),
    desarrollo_experimental: str = Form(default=""), analisis: str = Form(...),
    conclusiones: str = Form(...), preguntas_guia: str = Form(default=""),
    bibliografia: str = Form(...), x_agente_id: str = Header(default="cliente-movil-local"),
):
    verificar_acceso(x_agente_id)
    proyecto = obtener_sesion(proyecto_id)
    if not proyecto:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    try:
        ruta_final, _ = _construir_archivo_final(
            proyecto, formato, resumen, palabras_clave, abstract, keywords,
            introduccion, marco_teorico, desarrollo_experimental, analisis,
            conclusiones, preguntas_guia, bibliografia
        )
        mime = "application/pdf" if formato.lower() == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        resultado = subir_informe_a_drive(ruta_final, mime, carpeta_drive)
    except Exception as err:
        raise HTTPException(status_code=400, detail=str(err))
    return {"estado": "ok", "archivo": resultado}
