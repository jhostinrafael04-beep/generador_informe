from pathlib import Path
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm

def ensamblar_word(ruta_plantilla: Path, ruta_salida: Path, contexto: dict, imagenes: list = None) -> Path:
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
                
    contexto["imagenes"] = lista_imgs_render
    
    doc.render(contexto)
    doc.save(str(ruta_salida))
    return ruta_salida
