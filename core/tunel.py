import io
import json
import platform
import re
import secrets
import shutil
import subprocess
import sys
import threading
import qrcode
from pathlib import Path
from typing import Optional
from core.configuracion import BASE_DIR, PANAL_DIR

RUTA_CONFIG_TUNEL = PANAL_DIR / "tunel.dat"
_proceso_tunel: Optional[subprocess.Popen] = None
_url_publica: Optional[str] = None
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _ruta_recurso(nombre: str) -> Optional[Path]:
    candidatos = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidatos.append(Path(sys._MEIPASS) / "recursos" / nombre)
    candidatos.append(BASE_DIR / "recursos" / nombre)
    for c in candidatos:
        if c.exists():
            return c
    return None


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


def _buscar_tailscale() -> Optional[str]:
    binario = shutil.which("tailscale")
    if binario:
        return binario
    if platform.system() == "Windows":
        for p in [
            Path("C:/Program Files/Tailscale/tailscale.exe"),
            Path("C:/Program Files (x86)/Tailscale/tailscale.exe"),
        ]:
            if p.exists():
                return str(p)
    return None


def _run_quiet(cmd: list[str], timeout: int = 6):
    return subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
        creationflags=_CREATE_NO_WINDOW,
    )


def asegurar_tailscale_serve(puerto: int = 8000):
    def _tarea():
        binario = _buscar_tailscale()
        if not binario:
            return
        try:
            res = _run_quiet([binario, "status", "--json"], timeout=3)
            if res.returncode != 0 or json.loads(res.stdout).get("BackendState") != "Running":
                return
            serve_res = _run_quiet([binario, "serve", "status"], timeout=3)
            if serve_res.returncode == 0 and f":{puerto}" not in serve_res.stdout:
                _run_quiet([binario, "serve", "--bg", str(puerto)], timeout=5)
        except Exception:
            pass

    threading.Thread(target=_tarea, daemon=True).start()


def instalar_y_activar_tailscale(puerto: int = 8000) -> dict:
    url_existente = detectar_tailscale()
    if url_existente:
        asegurar_tailscale_serve(puerto)
        return {"estado": "ok", "url": url_existente}

    binario = _buscar_tailscale()
    if not binario:
        instalador = _ruta_recurso("tailscale-setup.exe")
        if instalador:
            subprocess.run([str(instalador)], check=False)
            binario = _buscar_tailscale()
        elif platform.system() == "Windows" and shutil.which("winget"):
            subprocess.run(
                ["winget", "install", "--id", "Tailscale.Tailscale", "-e", "--silent"],
                check=False,
            )
            binario = _buscar_tailscale()

    if not binario:
        return {
            "estado": "requiere_instalacion",
            "mensaje": "No se encontro Tailscale instalado ni el instalador embebido.",
        }

    try:
        subprocess.run(
            [binario, "up"],
            stdin=subprocess.DEVNULL,
            timeout=15,
            check=False,
            creationflags=_CREATE_NO_WINDOW,
        )
    except Exception:
        pass

    try:
        _run_quiet([binario, "serve", "--bg", str(puerto)], timeout=5)
    except Exception:
        pass

    url = detectar_tailscale()
    if not url:
        return {
            "estado": "pendiente_login",
            "mensaje": "Completa el inicio de sesion en Tailscale que se abrio en tu navegador (o en el icono de la bandeja del sistema) y vuelve a pulsar Activar Tailscale.",
        }
    return {"estado": "ok", "url": url}


def detectar_tailscale() -> Optional[str]:
    binario = _buscar_tailscale()
    if not binario:
        return None
    try:
        res = _run_quiet([binario, "status", "--json"], timeout=3)
        if res.returncode != 0:
            return None
        info = json.loads(res.stdout)
        if info.get("BackendState") != "Running":
            return None
        self_node = info.get("Self", {})
        dns_name = (self_node.get("DNSName") or "").rstrip(".")
        ips = self_node.get("TailscaleIPs") or []
        try:
            serve_res = _run_quiet([binario, "serve", "status"], timeout=2)
            if serve_res.returncode == 0 and dns_name and "https://" in serve_res.stdout:
                return f"https://{dns_name}"
        except Exception:
            pass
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
        creationflags=_CREATE_NO_WINDOW,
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
        creationflags=_CREATE_NO_WINDOW,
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
