
# core/configuracion.py
import os
import sys
import json
import uuid
import platform
import subprocess
from datetime import datetime
from pathlib import Path

# Detecta si corre como script Python o como ejecutable (.exe)
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent

PANAL_DIR = BASE_DIR / ".panal"

CARPETAS_TRABAJO = [
    BASE_DIR / "archivos" / "plantillas",
    BASE_DIR / "archivos" / "documentos",
    BASE_DIR / "archivos" / "imagenes",
    BASE_DIR / "archivos" / "exportados",
]

ARCHIVOS_CONTROL = {
    "identidad.dat": {
        "agente_id": "generador-informes-lab-v1",
        "nombre": "Generador de Informes de Laboratorio",
        "modelo_principal": "llama3",
        "modelo_vision": "moondream",
        "rol": "redaccion_cientifica_y_documentos",
        "creado_en": datetime.now().isoformat()
    },
    "certificado.dat": {
        "firma_local": str(uuid.uuid4()),
        "entorno": "localhost_lan",
        "estado": "activo",
        "verificado": True
    },
    "permisos.dat": {
        "agentes_autorizados": [
            "generador-informes-lab-v1",
            "orquestador-principal",
            "cliente-movil-local"
        ],
        "acceso_red_local_clientes": True,
        "lectura_externa": ["identidad.dat", "permisos.dat"],
        "escritura_externa": []
    },
    "historial.dat": {
        "eventos": []
    }
}

def proteger_archivo(ruta: Path, solo_lectura: bool = True):
    """Aplica atributos de oculto y solo lectura según el sistema operativo."""
    sistema = platform.system()
    if sistema == "Windows":
        attr = "+H +R" if solo_lectura else "+H -R"
        subprocess.run(["attrib", *attr.split(), str(ruta)], check=False)
    else:
        os.chmod(ruta, 0o444 if solo_lectura else 0o644)

def inicializar_entorno():
    """Crea las carpetas de archivos y protege el directorio .panal/."""
    for carpeta in CARPETAS_TRABAJO:
        carpeta.mkdir(parents=True, exist_ok=True)

    if not PANAL_DIR.exists():
        PANAL_DIR.mkdir(parents=True)
        if platform.system() == "Windows":
            subprocess.run(["attrib", "+H", str(PANAL_DIR)], check=False)

    for nombre_archivo, contenido_default in ARCHIVOS_CONTROL.items():
        ruta = PANAL_DIR / nombre_archivo
        if not ruta.exists():
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(contenido_default, f, indent=4, ensure_ascii=False)
            if nombre_archivo != "historial.dat":
                proteger_archivo(ruta, solo_lectura=True)

    registrar_evento("sistema", "Validación de manifiestos .panal/ y carpetas completada.")

def validar_agente(agente_id: str) -> bool:
    """Verifica si una IA externa o cliente tiene permiso en .panal/permisos.dat."""
    ruta_permisos = PANAL_DIR / "permisos.dat"
    if not ruta_permisos.exists():
        return False
    with open(ruta_permisos, "r", encoding="utf-8") as f:
        datos = json.load(f)
    return agente_id in datos.get("agentes_autorizados", [])

def registrar_evento(actor: str, accion: str):
    """Registra acciones en .panal/historial.dat en formato JSON."""
    ruta_historial = PANAL_DIR / "historial.dat"
    datos = {"eventos": []}
    if ruta_historial.exists():
        try:
            with open(ruta_historial, "r", encoding="utf-8") as f:
                datos = json.load(f)
        except json.JSONDecodeError:
            datos = {"eventos": []}
    
    datos["eventos"].append({
        "timestamp": datetime.now().isoformat(),
        "actor": actor,
        "accion": accion
    })
    
    with open(ruta_historial, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=4, ensure_ascii=False)
