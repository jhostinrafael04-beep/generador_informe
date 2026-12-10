import os
import cv2
from pathlib import Path
from llama_cpp import Llama
from huggingface_hub import hf_hub_download
from core.configuracion import BASE_DIR
from ocr.lector_ocr import extraer_texto_imagen

MODELOS_DIR = BASE_DIR / "modelos"
MODELOS_DIR.mkdir(parents=True, exist_ok=True)

REPO_TEXTO = "Qwen/Qwen2.5-3B-Instruct-GGUF"
ARCHIVO_TEXTO = "qwen2.5-3b-instruct-q4_k_m.gguf"

_llm_texto = None


def obtener_ruta_modelo_texto() -> Path:
    ruta_local = MODELOS_DIR / ARCHIVO_TEXTO
    if ruta_local.exists():
        return ruta_local
    descargado = hf_hub_download(
        repo_id=REPO_TEXTO,
        filename=ARCHIVO_TEXTO,
        local_dir=str(MODELOS_DIR),
    )
    return Path(descargado)


def obtener_llm_texto() -> Llama:
    global _llm_texto
    if _llm_texto is None:
        ruta = obtener_ruta_modelo_texto()
        _llm_texto = Llama(
            model_path=str(ruta),
            n_ctx=4096,
            n_threads=max(2, (os.cpu_count() or 4) - 1),
            verbose=False,
        )
    return _llm_texto


def generar_texto_local(prompt: str, sistema: str = "", temperatura: float = 0.25) -> str:
    llm = obtener_llm_texto()
    mensajes = []
    if sistema:
        mensajes.append({"role": "system", "content": sistema})
    mensajes.append({"role": "user", "content": prompt})

    resp = llm.create_chat_completion(
        messages=mensajes,
        temperature=temperatura,
        max_tokens=1800,
    )
    return resp["choices"][0]["message"]["content"].strip()


def analizar_imagen_local(ruta_imagen: str) -> str:
    texto_ocr = extraer_texto_imagen(ruta_imagen)
    img = cv2.imread(ruta_imagen)
    resolucion = f"{img.shape[1]}x{img.shape[0]} px" if img is not None else "desconocida"

    if texto_ocr and not texto_ocr.startswith("[Sin texto") and not texto_ocr.startswith("[Error"):
        prompt = (
            "Resume brevemente en una oracion tecnica para pie de figura de laboratorio "
            f"los instrumentos o lecturas visibles detectadas por OCR en esta foto ({resolucion}):\n"
            f"{texto_ocr[:700]}"
        )
        return generar_texto_local(prompt, temperatura=0.2)
    return f"Fotografia experimental del montaje ({resolucion}) adjunta al informe."
