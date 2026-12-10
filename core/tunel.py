import io
import json
import platform
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional

import qrcode
import requests

from core.configuracion import BASE_DIR, PANAL_DIR

RUTA_CONFIG_TUNEL = PANAL_DIR / "tunel.dat"
_proceso_tunel: Optional[subprocess.Popen] = None
_url_publica: Optional[str] = None
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _es_ip_virtual_o_invalida(ip: str) -> bool:
    if not ip or ip.startswith("127.") or ip.startswith("169.254."):
        return True
    if ip.startswith("192.168.56."):
        return True
    partes = ip.split(".")
    if len(partes) == 4 and partes[0] == "100":
        try:
            segundo = int(partes[1])
            if 64 <= segundo <= 127:
                return True
        except ValueError:
            pass
    return False


def obtener_ips_locales() -> list[str]:
    candidatas: list[str] = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip_ruta = s.getsockname()[0]
        s.close()
        if ip_ruta and not _es_ip_virtual_o_invalida(ip_ruta):
            candidatas.append(ip_ruta)
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not _es_ip_virtual_o_invalida(ip) and ip not in candidatas:
                candidatas.append(ip)
    except Exception:
        pass
    candidatas.sort(key=lambda x: (0 if x.startswith("192.168.") else (1 if x.startswith("10.") else 2)))
    return candidatas or ["127.0.0.1"]


def obtener_ip_local() -> str:
    return obtener_ips_locales()[0]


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
    url_existente = detectar_tailscale(puerto)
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

    url = detectar_tailscale(puerto)
    if not url:
        return {
            "estado": "pendiente_login",
            "mensaje": "Completa el inicio de sesion en Tailscale que se abrio en tu navegador (o en el icono de la bandeja del sistema) y vuelve a pulsar Activar Tailscale.",
        }
    return {"estado": "ok", "url": url}


def detectar_tailscale(puerto: int = 8000) -> Optional[str]:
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
        ips = self_node.get("TailscaleIPs") or []
        ips_v4 = [ip for ip in ips if "." in str(ip)]
        if ips_v4:
            return f"http://{ips_v4[0]}:{puerto}"
        dns_name = (self_node.get("DNSName") or "").rstrip(".")
        if dns_name:
            return f"http://{dns_name}:{puerto}"
    except Exception:
        return None
    return None


def _buscar_cloudflared() -> Optional[str]:
    binario = shutil.which("cloudflared")
    if binario:
        return binario
    nombre = "cloudflared.exe" if platform.system() == "Windows" else "cloudflared"
    local_bin = PANAL_DIR / "bin" / nombre
    if local_bin.exists():
        return str(local_bin)
    rec = _ruta_recurso(nombre)
    if rec:
        return str(rec)
    return None


def _asegurar_cloudflared() -> Optional[str]:
    existente = _buscar_cloudflared()
    if existente:
        return existente
    if platform.system() != "Windows":
        return None
    arch_raw = platform.machine().lower()
    arch = "386" if ("386" in arch_raw or arch_raw == "x86") else "amd64"
    url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-{arch}.exe"
    carpeta_bin = PANAL_DIR / "bin"
    carpeta_bin.mkdir(parents=True, exist_ok=True)
    destino = carpeta_bin / "cloudflared.exe"
    tmp = carpeta_bin / "cloudflared.exe.tmp"
    try:
        with requests.get(url, stream=True, timeout=120) as resp:
            resp.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        f.write(chunk)
        tmp.replace(destino)
        return str(destino)
    except Exception:
        if tmp.exists():
            try:
                tmp.unlink()
            except Exception:
                pass
        return None


def obtener_url_permanente() -> Optional[str]:
    cfg = _leer_config_tunel()
    if cfg.get("url_fija"):
        return cfg["url_fija"]
    return detectar_tailscale()


def obtener_url_nube() -> Optional[str]:
    if _proceso_tunel is not None and _proceso_tunel.poll() is not None:
        return None
    return _url_publica


def obtener_url_publica() -> Optional[str]:
    return obtener_url_nube() or obtener_url_permanente()


def iniciar_tunel_fijo_si_aplica() -> Optional[str]:
    global _proceso_tunel
    cfg = _leer_config_tunel()
    token = cfg.get("cloudflared_token", "").strip()
    if not token:
        return cfg.get("url_fija") or None
    if _proceso_tunel is not None and _proceso_tunel.poll() is None:
        return cfg.get("url_fija") or None
    binario = _asegurar_cloudflared()
    if not binario:
        return cfg.get("url_fija") or None
    _proceso_tunel = subprocess.Popen(
        [binario, "tunnel", "--no-autoupdate", "run", "--token", token],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=_CREATE_NO_WINDOW,
    )
    return cfg.get("url_fija") or None


def iniciar_tunel_internet(puerto: int = 8000, forzar_nube: bool = False) -> Optional[str]:
    global _proceso_tunel, _url_publica
    if not forzar_nube:
        permanente = iniciar_tunel_fijo_si_aplica() or obtener_url_permanente()
        if permanente:
            return permanente
    else:
        url_token = iniciar_tunel_fijo_si_aplica()
        if url_token:
            return url_token

    if _proceso_tunel is not None and _proceso_tunel.poll() is None and _url_publica:
        return _url_publica

    binario = _asegurar_cloudflared()
    if not binario:
        return None

    _url_publica = None
    _proceso_tunel = subprocess.Popen(
        [binario, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{puerto}"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=_CREATE_NO_WINDOW,
    )

    listo = threading.Event()
    proc = _proceso_tunel

    def _leer_salida():
        global _url_publica
        if not proc or not proc.stdout:
            listo.set()
            return
        try:
            for linea in proc.stdout:
                if not _url_publica:
                    match = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", linea)
                    if match:
                        _url_publica = match.group(0)
                        listo.set()
        finally:
            listo.set()

    threading.Thread(target=_leer_salida, daemon=True).start()
    listo.wait(timeout=15)
    return _url_publica


def generar_qr_png_bytes(url: str) -> bytes:
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
