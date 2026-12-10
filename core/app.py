import os
import platform
import sys
import time
import socket
import subprocess
import threading
from pathlib import Path
import requests
import uvicorn
import webview
from pydantic import BaseModel

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

from core.configuracion import inicializar_entorno, registrar_evento
from core.actualizador import (
    consultar_actualizacion,
    instalar_actualizacion_github,
    verificar_y_actualizar,
)
from core.tunel import (
    asegurar_tailscale_serve,
    guardar_config_conexion,
    iniciar_tunel_fijo_si_aplica,
    iniciar_tunel_internet,
    instalar_y_activar_tailscale,
    obtener_config_conexion,
    obtener_pin,
    obtener_url_permanente,
    obtener_url_publica,
    regenerar_pin,
)
from servidor.api import app


class ConfigTunelBody(BaseModel):
    url_fija: str = ""
    cloudflared_token: str = ""
    auto_iniciar: bool = False


def obtener_ip_local() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def registrar_en_menu_inicio_windows():
    if platform.system() != "Windows" or not getattr(sys, "frozen", False):
        return
    try:
        appdata = os.environ.get("APPDATA")
        if not appdata:
            return
        carpeta_programas = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        carpeta_programas.mkdir(parents=True, exist_ok=True)
        ruta_lnk = carpeta_programas / "Generador de Informes Lab.lnk"
        exe_path = str(Path(sys.executable).resolve())
        work_dir = str(Path(sys.executable).resolve().parent)

        lnk_ps = str(ruta_lnk).replace("'", "''")
        exe_ps = exe_path.replace("'", "''")
        dir_ps = work_dir.replace("'", "''")

        ps_script = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$sc = $ws.CreateShortcut('{lnk_ps}'); "
            f"$sc.TargetPath = '{exe_ps}'; "
            f"$sc.WorkingDirectory = '{dir_ps}'; "
            f"$sc.IconLocation = '{exe_ps},0'; "
            "$sc.Description = 'Generador Local de Informes de Laboratorio'; "
            "$sc.Save()"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        pass


@app.get("/api/info-red")
def info_red():
    ip = obtener_ip_local()
    pin = obtener_pin()
    url_perm = obtener_url_permanente()
    url_pub = obtener_url_publica()
    cfg = obtener_config_conexion()
    return {
        "url_celular": f"http://{ip}:8000/app/movil.html?pin={pin}",
        "url_permanente": f"{url_perm}/app/movil.html?pin={pin}" if url_perm else None,
        "url_internet": f"{url_pub}/app/movil.html?pin={pin}" if url_pub else None,
        "url_fija_guardada": cfg.get("url_fija", ""),
        "tiene_token_tunel": bool(cfg.get("cloudflared_token")),
        "pin": pin,
    }


@app.post("/api/config-red")
def config_red(body: ConfigTunelBody):
    cfg = guardar_config_conexion(
        url_fija=body.url_fija,
        cloudflared_token=body.cloudflared_token,
        auto_iniciar=body.auto_iniciar,
    )
    if body.cloudflared_token:
        iniciar_tunel_fijo_si_aplica()
    return {"estado": "ok", "url_fija": cfg.get("url_fija", ""), "pin": cfg.get("pin_acceso")}


@app.post("/api/regenerar-pin")
def api_regenerar_pin():
    return {"estado": "ok", "pin": regenerar_pin()}


@app.post("/api/instalar-tailscale")
def api_instalar_tailscale():
    return instalar_y_activar_tailscale(8000)


@app.post("/api/activar-tunel")
def activar_tunel():
    url_pub = iniciar_tunel_internet(8000)
    pin = obtener_pin()
    if not url_pub:
        return {
            "estado": "no_disponible",
            "mensaje": "Configura Tailscale o pega tu URL fija/token permanente para conectar fuera de casa.",
            "url_internet": None,
        }
    return {
        "estado": "ok",
        "url_internet": f"{url_pub}/app/movil.html?pin={pin}",
        "pin": pin,
    }


@app.get("/api/actualizacion/estado")
def api_estado_actualizacion():
    return consultar_actualizacion()


@app.post("/api/actualizacion/instalar")
def api_instalar_actualizacion():
    return instalar_actualizacion_github()


def iniciar_servidor():
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=None)


def esperar_servidor(url: str):
    for _ in range(30):
        try:
            requests.get(url, timeout=1)
            return
        except Exception:
            time.sleep(0.3)


def iniciar_aplicacion():
    inicializar_entorno()
    verificar_y_actualizar()
    threading.Thread(target=registrar_en_menu_inicio_windows, daemon=True).start()
    iniciar_tunel_fijo_si_aplica()
    asegurar_tailscale_serve(8000)
    ip_local = obtener_ip_local()
    registrar_evento("sistema", f"Aplicacion de escritorio iniciada (http://{ip_local}:8000)")
    hilo_servidor = threading.Thread(target=iniciar_servidor, daemon=True)
    hilo_servidor.start()
    url_local = "http://localhost:8000/app"
    esperar_servidor(url_local)
    webview.create_window(
        title="Generador Local de Informes de Laboratorio",
        url=url_local,
        width=1140,
        height=860,
        min_size=(400, 600),
    )
    webview.start()


if __name__ == "__main__":
    iniciar_aplicacion()
