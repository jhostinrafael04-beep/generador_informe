import io
import re
import secrets
import shutil
import subprocess
import threading
import qrcode
from typing import Optional

PIN_ACCESO = f"{secrets.randbelow(900000) + 100000}"
_proceso_tunel: Optional[subprocess.Popen] = None
_url_publica: Optional[str] = None


def obtener_pin() -> str:
    return PIN_ACCESO


def obtener_url_publica() -> Optional[str]:
    return _url_publica


def iniciar_tunel_internet(puerto: int = 8000) -> Optional[str]:
    global _proceso_tunel, _url_publica
    if _url_publica:
        return _url_publica

    binario = shutil.which("cloudflared")
    if not binario:
        return None

    _proceso_tunel = subprocess.Popen(
        [binario, "tunnel", "--url", f"http://localhost:{puerto}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    def _leer_salida():
        global _url_publica
        if not _proceso_tunel or not _proceso_tunel.stdout:
            return
        for linea in _proceso_tunel.stdout:
            match = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", linea)
            if match:
                _url_publica = match.group(0)
                break

    hilo = threading.Thread(target=_leer_salida, daemon=True)
    hilo.start()
    hilo.join(timeout=8)
    return _url_publica


def generar_qr_png_bytes(url: str) -> bytes:
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
