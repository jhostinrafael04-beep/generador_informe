import subprocess
import platform
from pathlib import Path

def convertir_a_pdf(ruta_docx: Path, carpeta_salida: Path) -> Path:
    comando = "soffice"
    if platform.system() == "Windows":
        ruta_win = Path("C:/Program Files/LibreOffice/program/soffice.exe")
        if ruta_win.exists():
            comando = str(ruta_win)

    subprocess.run([
        comando,
        "--headless",
        "--convert-to", "pdf",
        "--outdir", str(carpeta_salida),
        str(ruta_docx)
    ], check=True)
    
    return carpeta_salida / f"{ruta_docx.stem}.pdf"
