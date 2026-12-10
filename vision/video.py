import cv2
from pathlib import Path
from ocr.lector_ocr import extraer_texto_imagen


def procesar_video_laboratorio(ruta_video: Path, carpeta_salida: Path, max_frames: int = 5) -> tuple[list[Path], str]:
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(ruta_video))
    if not cap.isOpened():
        return [], f"[No se pudo abrir el video {ruta_video.name}]"

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    paso = max(1, total_frames // max_frames)

    frames_guardados: list[Path] = []
    textos_ocr: list[str] = []

    idx = 0
    capturados = 0
    while cap.isOpened() and capturados < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        if idx % paso == 0:
            nombre = f"{ruta_video.stem}_frame_{capturados + 1}.jpg"
            destino = carpeta_salida / nombre
            cv2.imwrite(str(destino), frame)
            frames_guardados.append(destino)

            texto = extraer_texto_imagen(str(destino))
            if texto and not texto.startswith("[Error") and not texto.startswith("[Sin texto"):
                textos_ocr.append(f"[Fotograma {capturados + 1}]: {texto}")
            capturados += 1
        idx += 1

    cap.release()
    return frames_guardados, "\n".join(textos_ocr)
