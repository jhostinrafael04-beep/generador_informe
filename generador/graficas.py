import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from servidor.motor_local import generar_texto_local


def detectar_y_generar_graficas(
    guia: str,
    datos_tablas: str,
    ocr_apuntes: str,
    carpeta_salida: Path,
    modo_graficas: str = "auto",
) -> list[dict]:
    if modo_graficas == "ninguna":
        return []

    carpeta_salida.mkdir(parents=True, exist_ok=True)

    prompt = f"""
    Analiza si los datos de la practica requieren graficas cientificas XY.
    Modo solicitado: {modo_graficas}.

    Guia: {guia[:1500]}
    Datos/Tablas: {datos_tablas[:2000]}
    Apuntes OCR: {ocr_apuntes[:1000]}

    Responde UNICAMENTE con un JSON valido con este formato exacto:
    {{
      "requiere_graficas": true,
      "graficas": [
        {{
          "titulo": "Voltaje vs Corriente",
          "eje_x": "Voltaje (V)",
          "eje_y": "Corriente (A)",
          "pie": "Figura X. Grafica experimental...",
          "regresion_lineal": true,
          "series": [
            {{"nombre": "Serie 1", "x": [0, 1, 2], "y": [0, 0.0021, 0.0042]}}
          ]
        }}
      ]
    }}
    Si es una practica cualitativa o sin suficientes pares numericos (X, Y), devuelve "requiere_graficas": false y "graficas": [].
    """

    crudo = generar_texto_local(prompt, temperatura=0.1)
    try:
        inicio = crudo.find("{")
        fin = crudo.rfind("}") + 1
        parsed = json.loads(crudo[inicio:fin])
    except Exception:
        return []

    if modo_graficas == "auto" and not parsed.get("requiere_graficas", False):
        return []

    resultados = []
    for i, g in enumerate(parsed.get("graficas", []), start=1):
        series = g.get("series", [])
        if not series:
            continue

        fig, ax = plt.subplots(figsize=(7, 4.4), dpi=180)
        dibujo_algo = False
        for s in series:
            x = np.array(s.get("x", []), dtype=float)
            y = np.array(s.get("y", []), dtype=float)
            if len(x) < 2 or len(x) != len(y):
                continue
            dibujo_algo = True
            ax.scatter(x, y, label=s.get("nombre", f"Serie {i}"))
            if g.get("regresion_lineal", True):
                m, b = np.polyfit(x, y, 1)
                x_line = np.linspace(x.min(), x.max(), 50)
                ax.plot(x_line, m * x_line + b, linestyle="--", alpha=0.8)

        if not dibujo_algo:
            plt.close(fig)
            continue

        ax.set_title(g.get("titulo", f"Grafica {i}"))
        ax.set_xlabel(g.get("eje_x", "X"))
        ax.set_ylabel(g.get("eje_y", "Y"))
        ax.grid(True, linestyle=":", alpha=0.6)
        if len(series) > 1:
            ax.legend()

        ruta_png = carpeta_salida / f"grafica_{i}.png"
        fig.tight_layout()
        fig.savefig(ruta_png)
        plt.close(fig)

        resultados.append({
            "ruta": str(ruta_png),
            "descripcion": g.get("pie", f"Figura {i}. {g.get('titulo', '')}"),
        })

    return resultados
