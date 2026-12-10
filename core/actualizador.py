import os
import sys
import json
import requests
from pathlib import Path
from core.configuracion import BASE_DIR, PANAL_DIR, registrar_evento

VERSION_ACTUAL = "1.0.2"
USUARIO_GITHUB = "TU_USUARIO_GITHUB"  # Cambia esto por tu usuario exacto de GitHub
REPO_GITHUB = "programador"

def limpiar_version_anterior():
    """Elimina el ejecutable viejo (.old) si hubo una actualizacion previa."""
    if getattr(sys, 'frozen', False):
        exe_viejo = Path(f"{sys.executable}.old")
        if exe_viejo.exists():
            try:
                exe_viejo.unlink()
            except Exception:
                pass

def obtener_llave_github() -> str:
    """Lee o crea el archivo de llave en .panal/ para acceder al repo privado."""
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
    """Consulta la ultima version en GitHub Releases y actualiza el .exe sin borrar datos."""
    limpiar_version_anterior()
    
    if not getattr(sys, 'frozen', False):
        return  # Solo aplica cuando corre como .exe

    token = obtener_llave_github()
    if not token:
        print("[INFO] Auto-actualizacion en espera (configura tu token en .panal/llave_github.dat).")
        return

    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    url_release = f"https://github.com{USUARIO_GITHUB}/{REPO_GITHUB}/releases/latest"

    try:
        resp = requests.get(url_release, headers=headers, timeout=10)
        if resp.status_code != 200:
            return

        datos_release = resp.json()
        ultima_version = datos_release.get("tag_name", "").lstrip("v")

        if ultima_version and ultima_version != VERSION_ACTUAL:
            print(f"[ACTUALIZACION] Nueva version disponible: {ultima_version} (Actual: {VERSION_ACTUAL})")
            
            # Buscar el archivo .exe adjunto en el Release
            assets = datos_release.get("assets", [])
            url_descarga = None
            for asset in assets:
                if asset["name"].endswith(".exe"):
                    url_descarga = asset["url"]
                    break

            if url_descarga:
                print("[ACTUALIZACION] Descargando nueva version en segundo plano...")
                headers_descarga = {
                    "Authorization": f"token {token}",
                    "Accept": "application/octet-stream"
                }
                r_exe = requests.get(url_descarga, headers=headers_descarga, stream=True, timeout=60)
                r_exe.raise_for_status()

                exe_actual = Path(sys.executable)
                exe_nuevo = exe_actual.with_suffix(".new")
                exe_viejo = Path(f"{sys.executable}.old")

                with open(exe_nuevo, "wb") as f:
                    for chunk in r_exe.iter_content(chunk_size=8192):
                        f.write(chunk)

                # Reemplazo seguro en caliente sin tocar .panal/ ni archivos/
                if exe_viejo.exists():
                    exe_viejo.unlink()
                os.rename(exe_actual, exe_viejo)
                os.rename(exe_nuevo, exe_actual)

                registrar_evento("actualizador", f"Aplicacion actualizada de {VERSION_ACTUAL} a {ultima_version}")
                print("[OK] Actualizacion lista. Cierra y vuelve a abrir el programa para usar la nueva version.\n")
    except Exception as e:
        print(f"[AVISO] No se pudo verificar actualizaciones: {e}")
