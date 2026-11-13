from pathlib import Path
import pandas as pd
import docx
from pypdf import PdfReader

def procesar_documentos_y_datos(ruta: Path) -> str:
    extension = ruta.suffix.lower()
    
    try:
        if extension in [".xlsx", ".xls"]:
            hojas = pd.read_excel(ruta, sheet_name=None)
            texto_excel = []
            for nombre_hoja, df in hojas.items():
                texto_excel.append(f"--- Hoja: {nombre_hoja} ---")
                texto_excel.append(df.to_string(index=False))
            return "\n".join(texto_excel)

        elif extension == ".csv":
            df = pd.read_csv(ruta)
            return df.to_string(index=False)

        elif extension == ".docx":
            doc = docx.Document(str(ruta))
            parrafos = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n".join(parrafos)

        elif extension == ".pdf":
            reader = PdfReader(str(ruta))
            paginas = []
            for page in reader.pages:
                texto = page.extract_text()
                if texto:
                    paginas.append(texto)
            return "\n".join(paginas)

        elif extension == ".txt":
            return ruta.read_text(encoding="utf-8", errors="ignore")

        else:
            return f"[Formato de archivo no soportado para extraccion directa: {extension}]"

    except Exception as e:
        return f"[Error al procesar el archivo {ruta.name}: {e}]"
