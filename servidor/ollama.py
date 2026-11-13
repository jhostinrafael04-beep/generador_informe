import base64
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

def generar_texto_llama3(prompt: str, sistema: str = "", temperatura: float = 0.3) -> str:
    payload = {
        "model": "llama3",
        "prompt": prompt,
        "system": sistema,
        "stream": False,
        "options": {
            "temperature": temperatura,
            "num_ctx": 4096
        }
    }
    try:
        respuesta = requests.post(OLLAMA_URL, json=payload, timeout=180)
        respuesta.raise_for_status()
        return respuesta.json().get("response", "").strip()
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Error al conectar con Llama 3 en Ollama: {e}")

def analizar_imagen_moondream(ruta_imagen: str) -> str:
    with open(ruta_imagen, "rb") as img_file:
        img_b64 = base64.b64encode(img_file.read()).decode("utf-8")

    payload = {
        "model": "moondream",
        "prompt": "Describe technically and objectively the laboratory setup, equipment, and visible measurements in this photo.",
        "images": [img_b64],
        "stream": False
    }
    try:
        respuesta = requests.post(OLLAMA_URL, json=payload, timeout=90)
        respuesta.raise_for_status()
        descripcion_en = respuesta.json().get("response", "").strip()
        
        prompt_es = (
            "Traduce al espanol tecnico de laboratorio la siguiente observacion de un montaje experimental. "
            "Se breve, objetivo y no inventes detalles:\n\n"
            f"{descripcion_en}"
        )
        return generar_texto_llama3(prompt_es, temperatura=0.2)
    except requests.exceptions.RequestException as e:
        return f"[No se pudo analizar la imagen con Moondream: {e}]"
