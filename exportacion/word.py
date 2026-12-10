from pathlib import Path
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm


def ensamblar_word(
    ruta_plantilla: Path,
    ruta_salida: Path,
    contexto: dict,
    imagenes: list = None,
    graficas: list = None,
) -> Path:
    doc = DocxTemplate(str(ruta_plantilla))

    lista_imgs_render = []
    if imagenes:
        for item in imagenes:
            ruta_img = Path(item["ruta"])
            if ruta_img.exists():
                lista_imgs_render.append({
                    "img": InlineImage(doc, str(ruta_img), width=Mm(120)),
                    "pie": item.get("descripcion", "")
                })

    lista_graficas_render = []
    if graficas:
        for item in graficas:
            ruta_g = Path(item["ruta"])
            if ruta_g.exists():
                lista_graficas_render.append({
                    "img": InlineImage(doc, str(ruta_g), width=Mm(135)),
                    "pie": item.get("descripcion", "")
                })

    contexto["imagenes"] = lista_imgs_render
    contexto["graficas"] = lista_graficas_render
    doc.render(contexto)
    doc.save(str(ruta_salida))
    return ruta_salida
