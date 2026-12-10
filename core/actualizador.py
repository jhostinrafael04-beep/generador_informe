import os
import sys
import json
import requests
from pathlib import Path
from core.configuracion import PANAL_DIR, registrar_evento

VERSION_ACTUAL = "1.1.0"
USUARIO_GITHUB = "jhostinrafael04-beep"
REPO_GITHUB = "generador_informe"


def limpiar_version_anterior():
    if getattr(sys, 'frozen', False):
        exe_viejo = Path(f"{sys.executable}.old")
        if exe_viejo.exists():
            try:
                exe_viejo.unlink()
            except Exception:
                pass


def obtener_llave_github() -> str:
    ruta_llave = PANAL_DIR / "llave_github.dat"
    if not ruta_llave.exists():
        datos_default = {
            "github_token": "PEGA_AQUI_TU_TOKEN_DE_GITHUB",
            "auto_actualizar": True
        }
        with open(ruta_llave, "w", encoding="utf-8") as f:
            json.dump(datos_default, f, indent=4)
        return ""

    try:
        with open(ruta_llave, "r", encoding="utf-8") as f:
            datos = json.load(f)
            token = datos.get("github_token", "")
            if token == "PEGA_AQUI_TU_TOKEN_DE_GITHUB" or not datos.get("auto_actualizar", True):
                return ""
            return token
    except Exception:
        return ""


def verificar_y_actualizar():
    limpiar_version_anterior()
    if not getattr(sys, 'frozen', False):
        return

    token = obtener_llave_github()
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"token {token}"

    url_release = f"https://api.github.com/repos/{USUARIO_GITHUB}/{REPO_GITHUB}/releases/latest"
    try:
        resp = requests.get(url_release, headers=headers, timeout=10)
        if resp.status_code != 200:
            return
        datos_release = resp.json()
        ultima_version = datos_release.get("tag_name", "").lstrip("v")
        if ultima_version and ultima_version != VERSION_ACTUAL:
            assets = datos_release.get("assets", [])
            url_descarga = None
            for asset in assets:
                if asset["name"].endswith(".exe"):
                    url_descarga = asset["url"]
                    break
            if url_descarga:
                headers_descarga = {"Accept": "application/octet-stream"}
                if token:
                    headers_descarga["Authorization"] = f"token {token}"
                r_exe = requests.get(url_descarga, headers=headers_descarga, stream=True, timeout=60)
                r_exe.raise_for_status()
                exe_actual = Path(sys.executable)
                exe_nuevo = exe_actual.with_suffix(".new")
                exe_viejo = Path(f"{sys.executable}.old")
                with open(exe_nuevo, "wb") as f:
                    for chunk in r_exe.iter_content(chunk_size=8192):
                        f.write(chunk)
                if exe_viejo.exists():
                    exe_viejo.unlink()
                os.rename(exe_actual, exe_viejo)
                os.rename(exe_nuevo, exe_actual)
                registrar_evento("actualizador", f"Aplicacion actualizada de {VERSION_ACTUAL} a {ultima_version}")
    except Exception as e:
        print(f"[AVISO] No se pudo verificar actualizaciones: {e}")
