import io
import json
import re
import secrets
import shutil
import subprocess
import threading
import qrcode
from typing import Optional
from core.configuracion import PANAL_DIR

RUTA_CONFIG_TUNEL = PANAL_DIR / "tunel.dat"

_proceso_tunel: Optional[subprocess.Popen] = None
_url_publica: Optional[str] = None


def _leer_config_tunel() -> dict:
    PANAL_DIR.mkdir(parents=True, exist_ok=True)
    if RUTA_CONFIG_TUNEL.exists():
        try:
            with open(RUTA_CONFIG_TUNEL, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("pin_acceso"):
                    return data
        except Exception:
            pass

    config_default = {
        "pin_acceso": f"{secrets.randbelow(900000) + 100000}",
        "url_fija": "",
        "cloudflared_token": "",
        "auto_iniciar_tunel": False,
    }
    _guardar_config_tunel(config_default)
    return config_default


def _guardar_config_tunel(data: dict):
    PANAL_DIR.mkdir(parents=True, exist_ok=True)
    with open(RUTA_CONFIG_TUNEL, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def obtener_pin() -> str:
    return _leer_config_tunel()["pin_acceso"]


def regenerar_pin() -> str:
    cfg = _leer_config_tunel()
    cfg["pin_acceso"] = f"{secrets.randbelow(900000) + 100000}"
    _guardar_config_tunel(cfg)
    return cfg["pin_acceso"]


def obtener_config_conexion() -> dict:
    return _leer_config_tunel()


def guardar_config_conexion(url_fija: str = "", cloudflared_token: str = "", auto_iniciar: bool = False) -> dict:
    cfg = _leer_config_tunel()
    cfg["url_fija"] = url_fija.strip().rstrip("/")
    cfg["cloudflared_token"] = cloudflared_token.strip()
    cfg["auto_iniciar_tunel"] = bool(auto_iniciar)
    _guardar_config_tunel(cfg)
    return cfg


def detectar_tailscale() -> Optional[str]:
    binario = shutil.which("tailscale")
    if not binario:
        return None
    try:
        res = subprocess.run([binario, "status", "--json"], capture_output=True, text=True, timeout=3)
        if res.returncode != 0:
            return None
        info = json.loads(res.stdout)
        self_node = info.get("Self", {})
        dns_name = (self_node.get("DNSName") or "").rstrip(".")
        ips = self_node.get("TailscaleIPs") or []

        serve_res = subprocess.run([binario, "serve", "status"], capture_output=True, text=True, timeout=2)
        if serve_res.returncode == 0 and dns_name and "https://" in serve_res.stdout:
            return f"https://{dns_name}"
        if dns_name:
            return f"http://{dns_name}:8000"
        if ips:
            return f"http://{ips[0]}:8000"
    except Exception:
        return None
    return None


def obtener_url_permanente() -> Optional[str]:
    cfg = _leer_config_tunel()
    if cfg.get("url_fija"):
        return cfg["url_fija"]
    return detectar_tailscale()


def obtener_url_publica() -> Optional[str]:
    return obtener_url_permanente() or _url_publica


def iniciar_tunel_fijo_si_aplica() -> Optional[str]:
    global _proceso_tunel
    cfg = _leer_config_tunel()
    token = cfg.get("cloudflared_token", "").strip()
    if not token or _proceso_tunel is not None:
        return obtener_url_permanente()
    binario = shutil.which("cloudflared")
    if not binario:
        return obtener_url_permanente()
    _proceso_tunel = subprocess.Popen(
        [binario, "tunnel", "run", "--token", token],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return obtener_url_permanente()


def iniciar_tunel_internet(puerto: int = 8000) -> Optional[str]:
    global _proceso_tunel, _url_publica
    permanente = iniciar_tunel_fijo_si_aplica()
    if permanente:
        return permanente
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
