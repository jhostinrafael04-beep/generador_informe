import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

import requests
import uvicorn
import webview
from fastapi import HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

from core.configuracion import inicializar_entorno, registrar_evento
from core.actualizador import (
    consultar_actualizacion,
    descargar_apk_release,
    guardar_llave_github,
    instalar_actualizacion_github,
    obtener_llave_github,
    verificar_y_actualizar,
)
from core.tunel import (
    asegurar_tailscale_serve,
    guardar_config_conexion,
    iniciar_tunel_fijo_si_aplica,
    iniciar_tunel_internet,
    instalar_y_activar_tailscale,
    obtener_config_conexion,
    obtener_ip_local,
    obtener_ips_locales,
    obtener_pin,
    obtener_url_nube,
    obtener_url_permanente,
    obtener_url_publica,
    regenerar_pin,
)
from servidor.api import app


class ConfigTunelBody(BaseModel):
    url_fija: str = ""
    cloudflared_token: str = ""
    auto_iniciar: bool = False


class TokenGithubBody(BaseModel):
    token: str = ""


def _exigir_pc_local(request: Request):
    if request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for"):
        raise HTTPException(status_code=403, detail="Solo disponible desde la PC local.")
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise HTTPException(status_code=403, detail="Solo disponible desde la PC local.")


def _exigir_pin_movil(request: Request, pin: str = ""):
    pin_recibido = (pin or request.headers.get("x-pin-acceso") or "").strip()
    if pin_recibido != obtener_pin():
        raise HTTPException(status_code=403, detail="PIN de acceso movil incorrecto.")


def _armar_enlace_movil(
    base_url: str,
    pin: str,
    wifi_base: str = "",
    ts_base: str = "",
    cf_base: str = "",
) -> str:
    params = [("pin", pin)]
    if wifi_base:
        params.append(("wifi", wifi_base))
    if ts_base:
        params.append(("ts", ts_base))
    if cf_base:
        params.append(("cf", cf_base))
    return f"{base_url.rstrip('/')}/app/movil.html?{urlencode(params)}"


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
def info_red(request: Request):
    _exigir_pc_local(request)
    ips = obtener_ips_locales()
    ip = ips[0]
    pin = obtener_pin()
    url_perm = obtener_url_permanente() or ""
    url_nube = obtener_url_nube() or ""
    url_pub = obtener_url_publica() or ""
    cfg = obtener_config_conexion()

    wifi_principal = f"http://{ip}:8000" if ip and ip != "127.0.0.1" else ""
    urls_locales = [
        _armar_enlace_movil(f"http://{x}:8000", pin, f"http://{x}:8000", url_perm, url_nube)
        for x in ips
    ]
    return {
        "ip_local": ip,
        "urls_locales": urls_locales,
        "url_celular": urls_locales[0],
        "url_nube": _armar_enlace_movil(url_nube, pin, wifi_principal, url_perm, url_nube) if url_nube else None,
        "url_permanente": _armar_enlace_movil(url_perm, pin, wifi_principal, url_perm, url_nube) if url_perm else None,
        "url_internet": _armar_enlace_movil(url_pub, pin, wifi_principal, url_perm, url_nube) if url_pub else None,
        "url_fija_guardada": cfg.get("url_fija", ""),
        "tiene_token_tunel": bool(cfg.get("cloudflared_token")),
        "pin": pin,
    }


@app.post("/api/abrir-firewall")
def api_abrir_firewall(request: Request):
    _exigir_pc_local(request)
    if platform.system() != "Windows":
        return {"estado": "ok", "mensaje": "Solo aplica en Windows."}
    try:
        ps = (
            "$arg = '/c netsh advfirewall firewall delete rule name=\"GeneradorInformesLab_8000\" & "
            "netsh advfirewall firewall add rule name=\"GeneradorInformesLab_8000\" "
            "dir=in action=allow protocol=TCP localport=8000 profile=any'; "
            "Start-Process -FilePath 'cmd.exe' -ArgumentList $arg -Verb RunAs -Wait -WindowStyle Hidden"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return {
            "estado": "ok",
            "mensaje": "Puerto 8000 abierto en el Firewall de Windows. Ya puedes conectar tu celular por Wi-Fi o Tailscale.",
        }
    except Exception as e:
        return {"estado": "error", "mensaje": f"No se pudo configurar el Firewall: {e}"}


@app.post("/api/config-red")
def config_red(request: Request, body: ConfigTunelBody):
    _exigir_pc_local(request)
    cfg = guardar_config_conexion(
        url_fija=body.url_fija,
        cloudflared_token=body.cloudflared_token,
        auto_iniciar=body.auto_iniciar,
    )
    if body.cloudflared_token:
        iniciar_tunel_fijo_si_aplica()
    return {"estado": "ok", "url_fija": cfg.get("url_fija", ""), "pin": cfg.get("pin_acceso")}


@app.post("/api/regenerar-pin")
def api_regenerar_pin(request: Request):
    _exigir_pc_local(request)
    return {"estado": "ok", "pin": regenerar_pin()}


@app.post("/api/instalar-tailscale")
def api_instalar_tailscale(request: Request):
    _exigir_pc_local(request)
    res = instalar_y_activar_tailscale(8000)
    if res.get("estado") == "ok" and res.get("url"):
        pin = obtener_pin()
        ip = obtener_ip_local()
        wifi_principal = f"http://{ip}:8000" if ip and ip != "127.0.0.1" else ""
        res["url_enlace"] = _armar_enlace_movil(
            res["url"], pin, wifi_principal, res["url"], obtener_url_nube() or ""
        )
    return res


@app.post("/api/activar-tunel")
def activar_tunel(request: Request):
    _exigir_pc_local(request)
    url_pub = iniciar_tunel_internet(8000, forzar_nube=True)
    pin = obtener_pin()
    if not url_pub:
        return {
            "estado": "no_disponible",
            "mensaje": "No se pudo iniciar el tunel de Datos Moviles. Verifica que tu PC tenga conexion a internet o intenta activar Tailscale.",
            "url_internet": None,
        }
    ip = obtener_ip_local()
    wifi_principal = f"http://{ip}:8000" if ip and ip != "127.0.0.1" else ""
    url_perm = obtener_url_permanente() or ""
    return {
        "estado": "ok",
        "url_internet": _armar_enlace_movil(url_pub, pin, wifi_principal, url_perm, url_pub),
        "pin": pin,
    }


@app.get("/api/actualizacion/estado")
def api_estado_actualizacion(request: Request):
    _exigir_pc_local(request)
    return consultar_actualizacion()


@app.post("/api/actualizacion/instalar")
def api_instalar_actualizacion(request: Request):
    _exigir_pc_local(request)
    return instalar_actualizacion_github()


@app.get("/api/actualizacion/token")
def api_obtener_estado_token(request: Request):
    _exigir_pc_local(request)
    return {"configurado": bool(obtener_llave_github())}


@app.post("/api/actualizacion/token")
def api_guardar_token_github(request: Request, body: TokenGithubBody):
    _exigir_pc_local(request)
    configurado = guardar_llave_github(body.token)
    estado = consultar_actualizacion()
    return {"estado": "ok", "configurado": configurado, "actualizacion": estado}


@app.get("/api/movil/actualizacion")
def api_movil_actualizacion(request: Request, pin: str = Query(default="")):
    _exigir_pin_movil(request, pin)
    info = consultar_actualizacion()
    return {
        "estado": info.get("estado"),
        "version_actual": info.get("version_actual"),
        "ultima_version": info.get("ultima_version"),
        "notas": info.get("notas", ""),
        "tiene_apk": bool(info.get("apk_asset_url") or info.get("apk_url")),
        "apk_nombre": info.get("apk_nombre") or "LabMovil.apk",
        "mensaje": info.get("mensaje", ""),
    }


@app.get("/api/movil/descargar-apk")
def api_movil_descargar_apk(request: Request, pin: str = Query(default="")):
    _exigir_pin_movil(request, pin)
    try:
        contenido, nombre = descargar_apk_release()
    except PermissionError as err:
        raise HTTPException(status_code=401, detail=str(err))
    except FileNotFoundError as err:
        raise HTTPException(status_code=404, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=502, detail=f"No se pudo descargar el APK desde GitHub: {err}")
    return Response(
        content=contenido,
        media_type="application/vnd.android.package-archive",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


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
