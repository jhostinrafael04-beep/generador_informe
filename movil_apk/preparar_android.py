import json
import os
import re
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
sys.path.insert(0, str(REPO_ROOT))

from servidor.iconos import generar_icono_png  # noqa: E402

ANDROID_NS = "http://schemas.android.com/apk/res/android"
ET.register_namespace("android", ANDROID_NS)


def _leer_version_app() -> tuple[str, int]:
    version_json = REPO_ROOT / "version.json"
    version_name = "1.0.0"
    if version_json.exists():
        try:
            data = json.loads(version_json.read_text(encoding="utf-8"))
            v = str(data.get("version") or "").strip().lstrip("vV")
            if v:
                version_name = v
        except Exception:
            pass
    partes = [int(p) if p.isdigit() else 0 for p in re.findall(r"\d+", version_name)]
    while len(partes) < 3:
        partes.append(0)
    version_code = max(1, partes[0] * 10000 + partes[1] * 100 + partes[2])
    return version_name, version_code


def preparar_www():
    www_dir = ROOT / "www"
    if www_dir.exists():
        shutil.rmtree(www_dir)
    www_dir.mkdir(parents=True, exist_ok=True)

    web_origen = REPO_ROOT / "cliente" / "web"
    movil_html = web_origen / "movil.html"
    if not movil_html.exists():
        raise FileNotFoundError(f"No existe {movil_html}")

    shutil.copy2(movil_html, www_dir / "index.html")
    shutil.copy2(movil_html, www_dir / "movil.html")

    version_json = REPO_ROOT / "version.json"
    if version_json.exists():
        shutil.copy2(version_json, www_dir / "version.json")

    for extra in ("manifest.webmanifest", "sw.js"):
        src = web_origen / extra
        if src.exists():
            shutil.copy2(src, www_dir / extra)

    try:
        urllib.request.urlretrieve(
            "https://cdn.jsdelivr.net/npm/jsqr@1.4.0/dist/jsQR.min.js",
            www_dir / "jsQR.min.js",
        )
        print("[APK] Lector QR offline (jsQR.min.js) descargado.")
    except Exception as e:
        print(f"[APK] Aviso descargando jsQR.min.js: {e}")

    (www_dir / "icon-192.png").write_bytes(generar_icono_png(192, maskable=False))
    (www_dir / "icon-512.png").write_bytes(generar_icono_png(512, maskable=False))
    (www_dir / "apple-touch-icon.png").write_bytes(generar_icono_png(180, maskable=False))
    print("[APK] Carpeta www preparada correctamente.")


def _asegurar_permiso(manifest: ET.Element, nombre: str, max_sdk: str | None = None):
    key = f"{{{ANDROID_NS}}}name"
    for elem in manifest.findall("uses-permission"):
        if elem.attrib.get(key) == nombre:
            if max_sdk:
                elem.attrib[f"{{{ANDROID_NS}}}maxSdkVersion"] = max_sdk
            return
    attrs = {key: nombre}
    if max_sdk:
        attrs[f"{{{ANDROID_NS}}}maxSdkVersion"] = max_sdk
    ET.SubElement(manifest, "uses-permission", attrs)


def _asegurar_feature(manifest: ET.Element, nombre: str, required: str = "false"):
    key = f"{{{ANDROID_NS}}}name"
    for elem in manifest.findall("uses-feature"):
        if elem.attrib.get(key) == nombre:
            return
    ET.SubElement(
        manifest,
        "uses-feature",
        {key: nombre, f"{{{ANDROID_NS}}}required": required},
    )


def _asegurar_queries_camara(manifest: ET.Element):
    key = f"{{{ANDROID_NS}}}name"
    queries = manifest.find("queries")
    if queries is None:
        queries = ET.SubElement(manifest, "queries")
    existentes = set()
    for intent in queries.findall("intent"):
        action = intent.find("action")
        if action is not None and key in action.attrib:
            existentes.add(action.attrib[key])
    acciones = (
        "android.media.action.IMAGE_CAPTURE",
        "android.media.action.VIDEO_CAPTURE",
        "android.intent.action.GET_CONTENT",
    )
    for act in acciones:
        if act not in existentes:
            intent = ET.SubElement(queries, "intent")
            ET.SubElement(intent, "action", {key: act})


def parchar_manifest(manifest_path: Path):
    tree = ET.parse(manifest_path)
    root = tree.getroot()
    _asegurar_permiso(root, "android.permission.INTERNET")
    _asegurar_permiso(root, "android.permission.CAMERA")
    _asegurar_permiso(root, "android.permission.READ_MEDIA_IMAGES")
    _asegurar_permiso(root, "android.permission.READ_MEDIA_VIDEO")
    _asegurar_permiso(root, "android.permission.READ_EXTERNAL_STORAGE", max_sdk="32")
    _asegurar_feature(root, "android.hardware.camera", required="false")
    _asegurar_queries_camara(root)

    app_elem = root.find("application")
    if app_elem is not None:
        app_elem.attrib[f"{{{ANDROID_NS}}}usesCleartextTraffic"] = "true"

    tree.write(manifest_path, encoding="utf-8", xml_declaration=True)
    print(f"[APK] AndroidManifest.xml actualizado: {manifest_path}")


def parchar_build_gradle(gradle_path: Path):
    if not gradle_path.exists():
        return
    contenido = gradle_path.read_text(encoding="utf-8")
    version_name, version_code = _leer_version_app()

    contenido = re.sub(r"\bversionCode\s+\d+", f"versionCode {version_code}", contenido, count=1)
    contenido = re.sub(r'\bversionName\s+"[^"]*"', f'versionName "{version_name}"', contenido, count=1)

    if "abortOnError" not in contenido and "android {" in contenido:
        bloque_lint = "\n    lint {\n        abortOnError false\n        checkReleaseBuilds false\n    }\n"
        contenido = contenido.replace("android {", "android {" + bloque_lint, 1)

    ks_path = os.environ.get("ANDROID_KEYSTORE_PATH", "").strip()
    if ks_path and Path(ks_path).exists() and "signingConfigs" not in contenido:
        bloque_signing = """    signingConfigs {
        release {
            storeFile file(System.getenv("ANDROID_KEYSTORE_PATH"))
            storePassword System.getenv("ANDROID_KEYSTORE_PASS")
            keyAlias(System.getenv("ANDROID_KEY_ALIAS") ?: "labmovil")
            keyPassword(System.getenv("ANDROID_KEY_PASS") ?: System.getenv("ANDROID_KEYSTORE_PASS"))
        }
    }
    buildTypes {"""
        if "buildTypes {" in contenido:
            contenido = contenido.replace("buildTypes {", bloque_signing, 1)
            contenido = re.sub(
                r"(buildTypes\s*\{\s*release\s*\{)",
                r"\1\n            signingConfig signingConfigs.release",
                contenido,
                count=1,
            )
            print("[APK] Firma fija de Release configurada desde ANDROID_KEYSTORE_PATH.")

    gradle_path.write_text(contenido, encoding="utf-8")
    print(f"[APK] build.gradle actualizado (versionCode={version_code}, versionName={version_name}).")


def generar_iconos_android(res_dir: Path):
    densidades = {
        "mipmap-mdpi": (48, 108),
        "mipmap-hdpi": (72, 162),
        "mipmap-xhdpi": (96, 216),
        "mipmap-xxhdpi": (144, 324),
        "mipmap-xxxhdpi": (192, 432),
    }
    for carpeta, (tam_std, tam_fg) in densidades.items():
        destino = res_dir / carpeta
        destino.mkdir(parents=True, exist_ok=True)
        icono_std = generar_icono_png(tam_std, maskable=False)
        icono_fg = generar_icono_png(tam_fg, maskable=True)
        (destino / "ic_launcher.png").write_bytes(icono_std)
        (destino / "ic_launcher_round.png").write_bytes(icono_std)
        (destino / "ic_launcher_foreground.png").write_bytes(icono_fg)

    color_fondo = "#FFFFFF" if (REPO_ROOT / "recursos" / "logo.png").exists() else "#0F172A"
    bg_xml = res_dir / "values" / "ic_launcher_background.xml"
    bg_xml.parent.mkdir(parents=True, exist_ok=True)
    bg_xml.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        f'    <color name="ic_launcher_background">{color_fondo}</color>\n'
        "</resources>\n",
        encoding="utf-8",
    )
    print("[APK] Iconos nativos de Android generados.")


def post_capacitor():
    android_app = ROOT / "android" / "app"
    manifest = android_app / "src" / "main" / "AndroidManifest.xml"
    if not manifest.exists():
        raise FileNotFoundError(f"No existe {manifest}")
    parchar_manifest(manifest)
    parchar_build_gradle(android_app / "build.gradle")
    generar_iconos_android(android_app / "src" / "main" / "res")


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "--pre"
    if modo == "--pre":
        preparar_www()
    elif modo == "--post":
        post_capacitor()
    else:
        raise SystemExit(f"Modo desconocido: {modo}")
