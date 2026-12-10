import sys
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from core.configuracion import PANAL_DIR, BASE_DIR

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def _obtener_credentials_path() -> Path:
    candidatos = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidatos.append(Path(sys._MEIPASS) / "recursos" / "credentials.json")
    candidatos.extend([
        BASE_DIR / "recursos" / "credentials.json",
        PANAL_DIR / "credentials.json",
        BASE_DIR / "credentials.json",
    ])
    for ruta in candidatos:
        if ruta.exists():
            return ruta
    raise RuntimeError(
        "No se encontro 'credentials.json' embebido en el ejecutable ni en .panal/."
    )


def _buscar_o_crear_carpeta(service, nombre_carpeta: str) -> str:
    consulta = (
        f"name='{nombre_carpeta}' and mimeType='application/vnd.google-apps.folder' "
        "and trashed=false"
    )
    resp = service.files().list(q=consulta, fields="files(id, name)", spaces="drive").execute()
    archivos = resp.get("files", [])
    if archivos:
        return archivos[0]["id"]

    creada = service.files().create(
        body={"name": nombre_carpeta, "mimeType": "application/vnd.google-apps.folder"},
        fields="id",
    ).execute()
    return creada["id"]


def subir_informe_a_drive(
    ruta_archivo: Path,
    mime_type: str,
    carpeta_nombre: str = "Informes de Laboratorio",
) -> dict:
    ruta_credenciales = _obtener_credentials_path()
    flow = InstalledAppFlow.from_client_secrets_file(str(ruta_credenciales), SCOPES)
    creds = flow.run_local_server(port=0, prompt="select_account")
    service = build("drive", "v3", credentials=creds)

    carpeta_id = _buscar_o_crear_carpeta(service, carpeta_nombre)
    media = MediaFileUpload(str(ruta_archivo), mimetype=mime_type, resumable=True)
    archivo = service.files().create(
        body={"name": ruta_archivo.name, "parents": [carpeta_id]},
        media_body=media,
        fields="id, name, webViewLink",
    ).execute()

    return {
        "id": archivo.get("id", ""),
        "nombre": archivo.get("name", ruta_archivo.name),
        "enlace": archivo.get("webViewLink", ""),
    }
