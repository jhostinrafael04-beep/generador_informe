import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile
from pathlib import Path
import requests
from core.configuracion import BASE_DIR, PANAL_DIR, registrar_evento

USUARIO_GITHUB = "jhostinrafael04-beep"
REPO_GITHUB = "generador_informe"


def obtener_version_actual() -> str:
    candidatos = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidatos.append(Path(sys._MEIPASS) / "version.json")
    candidatos.append(BASE_DIR / "version.json")
    for ruta in candidatos:
        if ruta.exists():
            try:
                data = json.loads(ruta.read_text(encoding="utf-8"))
                ver = str(data.get("version", "")).strip()
                if ver:
                    return ver
            except Exception:
                pass
    return "1.2.4"


def _tuple_version(ver: str) -> tuple[int, ...]:
    nums = [int(n) for n in re.findall(r"\d+", ver or "0")]
    return tuple(nums) if nums else (0,)


def _es_version_mayor(nueva: str, actual: str) -> bool:
    a = _tuple_version(nueva)
    b = _tuple_version(actual)
    longitud = max(len(a), len(b))
    a += (0,) * (longitud - len(a))
    b += (0,) * (longitud - len(b))
    return a > b


def limpiar_version_anterior():
    temp_upd = Path(tempfile.gettempdir()) / "labinformes_update"
    if temp_upd.exists():
        try:
            shutil.rmtree(temp_upd, ignore_errors=True)
        except Exception:
            pass
    if getattr(sys, "frozen", False):
        exe_viejo = Path(f"{sys.executable}.old")
        if exe_viejo.exists():
            try:
                exe_viejo.unlink()
            except Exception:
                pass


def obtener_llave_github() -> str:
    ruta_llave = PANAL_DIR / "llave_github.dat"
    if not ruta_llave.exists():
        return ""
    try:
        datos = json.loads(ruta_llave.read_text(encoding="utf-8"))
        token = str(datos.get("github_token", "")).strip()
        if not token or token == "PEGA_AQUI_TU_TOKEN_DE_GITHUB":
            return ""
        return token
    except Exception:
        return ""


def guardar_llave_github(token: str) -> bool:
    PANAL_DIR.mkdir(parents=True, exist_ok=True)
    ruta_llave = PANAL_DIR / "llave_github.dat"
    token_limpio = (token or "").strip()
    if ruta_llave.exists() and platform.system() == "Windows":
        subprocess.run(
            ["attrib", "-R", str(ruta_llave)],
            check=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    datos = {
        "github_token": token_limpio,
        "auto_actualizar": True,
    }
    ruta_llave.write_text(json.dumps(datos, indent=4, ensure_ascii=False), encoding="utf-8")
    return bool(token_limpio)


def _headers_github(token: str = "", binario: bool = False) -> dict:
    headers = {
        "Accept": "application/octet-stream" if binario else "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GeneradorInformes-Updater",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _tiene_acceso_repo(token: str) -> bool:
    if not token:
        return False
    url_repo = f"https://api.github.com/repos/{USUARIO_GITHUB}/{REPO_GITHUB}"
    try:
        r = requests.get(url_repo, headers=_headers_github(token), timeout=10)
        return r.status_code == 200
    except Exception:
        return False


def consultar_actualizacion() -> dict:
    version_actual = obtener_version_actual()
    token = obtener_llave_github()
    url_release = f"https://api.github.com/repos/{USUARIO_GITHUB}/{REPO_GITHUB}/releases/latest"

    try:
        resp = requests.get(url_release, headers=_headers_github(token), timeout=12)
        if resp.status_code in (401, 403, 404):
            if resp.status_code == 404 and token and _tiene_acceso_repo(token):
                return {
                    "estado": "actualizado",
                    "version_actual": version_actual,
                    "ultima_version": version_actual,
                    "tiene_token": True,
                    "mensaje": "No hay versiones publicadas todavia en GitHub Releases.",
                    "puede_autoinstalar": False,
                }
            return {
                "estado": "requiere_token",
                "version_actual": version_actual,
                "ultima_version": version_actual,
                "tiene_token": bool(token),
                "mensaje": (
                    "El repositorio es privado. Pega tu Token de lectura de GitHub en 'Token GitHub' para consultar actualizaciones."
                    if not token
                    else f"GitHub rechazo el acceso (HTTP {resp.status_code}). Verifica que tu token tenga permiso 'Contents: Read-only' sobre {REPO_GITHUB}."
                ),
                "puede_autoinstalar": False,
            }
        resp.raise_for_status()
        datos = resp.json()
    except Exception as e:
        return {
            "estado": "error",
            "version_actual": version_actual,
            "tiene_token": bool(token),
            "mensaje": f"No se pudo consultar GitHub: {e}",
            "puede_autoinstalar": False,
        }

    ultima_version = str(datos.get("tag_name", "")).lstrip("vV").strip()
    assets = datos.get("assets") or []

    asset_zip = None
    asset_exe = None
    asset_apk = None
    for a in assets:
        nombre = str(a.get("name", ""))
        lower = nombre.lower()
        if lower.endswith(".zip") and "windows" in lower:
            asset_zip = a
        elif lower.endswith(".zip") and not asset_zip:
            asset_zip = a
        elif lower.endswith(".exe"):
            asset_exe = a
        elif lower.endswith(".apk"):
            asset_apk = a

    asset_elegido = asset_zip or asset_exe
    hay_nueva = bool(ultima_version and _es_version_mayor(ultima_version, version_actual))
    es_frozen = getattr(sys, "frozen", False) and platform.system() == "Windows"

    return {
        "estado": "disponible" if hay_nueva else "actualizado",
        "version_actual": version_actual,
        "ultima_version": ultima_version or version_actual,
        "tiene_token": bool(token),
        "notas": (datos.get("body") or "").strip(),
        "url_release": datos.get("html_url", f"https://github.com/{USUARIO_GITHUB}/{REPO_GITHUB}/releases"),
        "puede_autoinstalar": bool(es_frozen and asset_elegido),
        "es_frozen": bool(es_frozen),
        "asset_nombre": asset_elegido.get("name") if asset_elegido else None,
        "asset_url": asset_elegido.get("url") if asset_elegido else None,
        "asset_browser_url": asset_elegido.get("browser_download_url") if asset_elegido else None,
        "apk_nombre": asset_apk.get("name") if asset_apk else None,
        "apk_asset_url": asset_apk.get("url") if asset_apk else None,
        "apk_url": asset_apk.get("browser_download_url") if asset_apk else None,
        "mensaje": (
            f"Nueva version v{ultima_version} disponible (tienes v{version_actual})."
            if hay_nueva
            else f"Ya tienes la ultima version (v{version_actual})."
        ),
    }


def descargar_apk_release() -> tuple[bytes, str]:
    info = consultar_actualizacion()
    if info.get("estado") == "requiere_token":
        raise PermissionError(info.get("mensaje") or "Se requiere Token de GitHub en el PC.")
    if info.get("estado") == "error":
        raise RuntimeError(info.get("mensaje") or "No se pudo consultar GitHub.")

    apk_asset_url = info.get("apk_asset_url") or info.get("apk_url")
    apk_nombre = str(info.get("apk_nombre") or "LabMovil.apk")
    if not apk_asset_url:
        raise FileNotFoundError("La ultima version publicada no contiene un archivo .apk.")

    token = obtener_llave_github()
    resp = requests.get(
        apk_asset_url,
        headers=_headers_github(token, binario=True),
        timeout=120,
        allow_redirects=True,
    )
    resp.raise_for_status()
    return resp.content, apk_nombre


def _encontrar_carpeta_raiz_extraida(carpeta: Path, nombre_exe: str) -> Path:
    if (carpeta / nombre_exe).exists():
        return carpeta
    for candidato in carpeta.rglob(nombre_exe):
        return candidato.parent
    hijos = [p for p in carpeta.iterdir() if p.is_dir()]
    if len(hijos) == 1:
        return hijos[0]
    return carpeta


def instalar_actualizacion_github(forzar: bool = False) -> dict:
    info = consultar_actualizacion()
    if info.get("estado") in ("error", "requiere_token"):
        return info

    if info.get("estado") != "disponible" and not forzar:
        return info

    if not getattr(sys, "frozen", False) or platform.system() != "Windows":
        return {
            "estado": "solo_ejecutable",
            "version_actual": info.get("version_actual"),
            "ultima_version": info.get("ultima_version"),
            "url_release": info.get("url_release"),
            "mensaje": "Estas ejecutando la app desde codigo fuente (no como .exe compilado). Actualiza con git pull.",
        }

    asset_url = info.get("asset_url")
    asset_nombre = str(info.get("asset_nombre") or "")
    if not asset_url:
        return {
            "estado": "error",
            "mensaje": "La release en GitHub no contiene el paquete ZIP de Windows todavia.",
        }

    token = obtener_llave_github()
    temp_dir = Path(tempfile.gettempdir()) / "labinformes_update"
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    archivo_descarga = temp_dir / (asset_nombre or "update.zip")
    carpeta_nuevo = temp_dir / "nuevo"
    carpeta_nuevo.mkdir(parents=True, exist_ok=True)

    try:
        r = requests.get(
            asset_url,
            headers=_headers_github(token, binario=True),
            stream=True,
            timeout=180,
            allow_redirects=True,
        )
        r.raise_for_status()
        with open(archivo_descarga, "wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
    except Exception as e:
        return {"estado": "error", "mensaje": f"Error descargando actualizacion desde GitHub: {e}"}

    exe_actual = Path(sys.executable).resolve()
    app_dir = exe_actual.parent

    if archivo_descarga.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(archivo_descarga, "r") as zf:
                zf.extractall(carpeta_nuevo)
            origen_copia = _encontrar_carpeta_raiz_extraida(carpeta_nuevo, exe_actual.name)
        except Exception as e:
            return {"estado": "error", "mensaje": f"El ZIP descargado esta danado o incompleto: {e}"}
    else:
        shutil.copy2(archivo_descarga, carpeta_nuevo / exe_actual.name)
        origen_copia = carpeta_nuevo

    bat_path = temp_dir / "aplicar_update.bat"
    pid = os.getpid()
    bat_contenido = (
        "@echo off\r\n"
        "setlocal\r\n"
        f'set "PID_APP={pid}"\r\n'
        f'set "ORIGEN={origen_copia}"\r\n'
        f'set "DESTINO={app_dir}"\r\n'
        f'set "EXE_PATH={exe_actual}"\r\n'
        ":esperar\r\n"
        'tasklist /FI "PID eq %PID_APP%" 2>NUL | find /I "%PID_APP%" >NUL\r\n'
        "if not errorlevel 1 (\r\n"
        "    timeout /t 1 /nobreak >NUL\r\n"
        "    goto esperar\r\n"
        ")\r\n"
        "timeout /t 1 /nobreak >NUL\r\n"
        'robocopy "%ORIGEN%" "%DESTINO%" /E /IS /IT /R:5 /W:1 /NFL /NDL /NJH /NJS /NC /NS\r\n'
        'start "" "%EXE_PATH%"\r\n'
        f'rmdir /s /q "{temp_dir}" >NUL 2>&1\r\n'
    )
    bat_path.write_text(bat_contenido, encoding="utf-8")

    registrar_evento(
        "actualizador",
        f"Instalando actualizacion de v{info.get('version_actual')} a v{info.get('ultima_version')}",
    )

    flags = (
        getattr(subprocess, "DETACHED_PROCESS", 0)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )
    subprocess.Popen(
        ["cmd.exe", "/c", str(bat_path)],
        creationflags=flags,
        close_fds=True,
    )

    threading.Timer(1.0, lambda: os._exit(0)).start()

    return {
        "estado": "reiniciando",
        "version": info.get("ultima_version"),
        "mensaje": f"Descarga completa. Actualizando a v{info.get('ultima_version')} y reiniciando la aplicacion...",
    }


def verificar_y_actualizar():
    limpiar_version_anterior()
