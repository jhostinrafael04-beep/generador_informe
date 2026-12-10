import shutil
import subprocess
import platform
from pathlib import Path


def convertir_a_pdf(ruta_docx: Path, carpeta_salida: Path) -> Path:
    comando = shutil.which("soffice")
    if not comando and platform.system() == "Windows":
        for c in [
            Path("C:/Program Files/LibreOffice/program/soffice.exe"),
            Path("C:/Program Files (x86)/LibreOffice/program/soffice.exe"),
        ]:
            if c.exists():
                comando = str(c)
                break

    if not comando:
        raise RuntimeError(
            "No se encontro LibreOffice (soffice) instalado en el PC para convertir a PDF. "
            "Instala LibreOffice o descarga primero el archivo Word (.docx)."
        )

    subprocess.run([comando, "--headless", "--convert-to", "pdf", "--outdir", str(carpeta_salida), str(ruta_docx)], check=True)
    return carpeta_salida / f"{ruta_docx.stem}.pdf"
