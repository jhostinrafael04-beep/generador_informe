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
    if "abortOnError" not in contenido and "android {" in contenido:
        bloque_lint = "\n    lint {\n        abortOnError false\n        checkReleaseBuilds false\n    }\n"
        contenido = contenido.replace("android {", "android {" + bloque_lint, 1)
        gradle_path.write_text(contenido, encoding="utf-8")
        print("[APK] build.gradle actualizado con reglas lint seguras para CI.")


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
