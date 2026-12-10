import os
import sys
import time
import socket
import threading
import requests
import uvicorn
import webview

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

from core.configuracion import inicializar_entorno, registrar_evento
from core.actualizador import verificar_y_actualizar
from core.tunel import obtener_pin, obtener_url_publica, iniciar_tunel_internet
from servidor.api import app


def obtener_ip_local() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


@app.get("/api/info-red")
def info_red():
    ip = obtener_ip_local()
    pin = obtener_pin()
    url_pub = obtener_url_publica()
    return {
        "url_celular": f"http://{ip}:8000/app?pin={pin}",
        "url_internet": f"{url_pub}/app?pin={pin}" if url_pub else None,
        "pin": pin,
    }


@app.post("/api/activar-tunel")
def activar_tunel():
    url_pub = iniciar_tunel_internet(8000)
    pin = obtener_pin()
    if not url_pub:
        return {
            "estado": "no_disponible",
            "mensaje": "Instala cloudflared en el PC para activar el enlace por internet.",
            "url_internet": None,
        }
    return {
        "estado": "ok",
        "url_internet": f"{url_pub}/app?pin={pin}",
        "pin": pin,
    }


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
    ip_local = obtener_ip_local()
    registrar_evento("sistema", f"Aplicacion de escritorio iniciada (http://{ip_local}:8000)")
    hilo_servidor = threading.Thread(target=iniciar_servidor, daemon=True)
    hilo_servidor.start()
    url_local = "http://localhost:8000/app"
    esperar_servidor(url_local)
    webview.create_window(
        title="Generador Local de Informes de Laboratorio",
        url=url_local,
        width=1100,
        height=840,
        min_size=(400, 600)
    )
    webview.start()


if __name__ == "__main__":
    iniciar_aplicacion()
