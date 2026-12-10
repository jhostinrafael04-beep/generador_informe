import io
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from core.configuracion import BASE_DIR


def _buscar_logo_personalizado() -> Path | None:
    candidatos = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidatos.append(Path(sys._MEIPASS) / "recursos" / "logo.png")
    candidatos.append(BASE_DIR / "recursos" / "logo.png")
    candidatos.append(Path(__file__).resolve().parent.parent / "recursos" / "logo.png")
    for c in candidatos:
        if c.exists():
            return c
    return None


def generar_icono_png(tamano: int = 192, maskable: bool = False) -> bytes:
    ruta_logo = _buscar_logo_personalizado()
    if ruta_logo:
        logo = Image.open(ruta_logo).convert("RGBA")
        escala = 0.66 if maskable else 0.86
        lado_obj = max(16, int(tamano * escala))
        logo.thumbnail((lado_obj, lado_obj), Image.Resampling.LANCZOS)

        if maskable:
            lienzo = Image.new("RGBA", (tamano, tamano), (255, 255, 255, 255))
            ox = (tamano - logo.width) // 2
            oy = (tamano - logo.height) // 2
            lienzo.paste(logo, (ox, oy), logo)
        else:
            fondo = Image.new("RGBA", (tamano, tamano), (255, 255, 255, 255))
            ox = (tamano - logo.width) // 2
            oy = (tamano - logo.height) // 2
            fondo.paste(logo, (ox, oy), logo)

            mascara = Image.new("L", (tamano, tamano), 0)
            draw_m = ImageDraw.Draw(mascara)
            radio = int(tamano * 0.22)
            draw_m.rounded_rectangle([0, 0, tamano - 1, tamano - 1], radius=radio, fill=255)

            lienzo = Image.new("RGBA", (tamano, tamano), (0, 0, 0, 0))
            lienzo.paste(fondo, (0, 0), mascara)

        buf = io.BytesIO()
        lienzo.save(buf, format="PNG")
        return buf.getvalue()

    img = Image.new("RGBA", (tamano, tamano), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    margen = int(tamano * (0.18 if maskable else 0.10))
    if not maskable:
        radio = int(tamano * 0.22)
        draw.rounded_rectangle(
            [0, 0, tamano - 1, tamano - 1],
            radius=radio,
            fill=(15, 23, 42, 255),
        )
    cx = tamano // 2
    cuello_w = int((tamano - 2 * margen) * 0.28)
    top_y = margen + int(tamano * 0.04)
    neck_y = margen + int((tamano - 2 * margen) * 0.34)
    bot_y = tamano - margen - int(tamano * 0.04)
    base_half = int((tamano - 2 * margen) * 0.40)
    borde = max(3, tamano // 32)
    draw.rectangle(
        [cx - cuello_w // 2 - borde, top_y - borde, cx + cuello_w // 2 + borde, top_y + borde],
        fill=(110, 231, 183, 255),
    )
    matraz = [
        (cx - cuello_w // 2, top_y),
        (cx + cuello_w // 2, top_y),
        (cx + cuello_w // 2, neck_y),
        (cx + base_half, bot_y - int(tamano * 0.06)),
        (cx + base_half - int(tamano * 0.05), bot_y),
        (cx - base_half + int(tamano * 0.05), bot_y),
        (cx - base_half, bot_y - int(tamano * 0.06)),
        (cx - cuello_w // 2, neck_y),
    ]
    draw.polygon(matraz, fill=(6, 78, 59, 255), outline=(16, 185, 129, 255), width=borde)
    liq_top = int(neck_y + (bot_y - neck_y) * 0.42)
    liq_half = int(base_half * 0.72)
    liquido = [
        (cx - liq_half, liq_top),
        (cx + liq_half, liq_top),
        (cx + base_half - int(tamano * 0.06), bot_y - borde),
        (cx - base_half + int(tamano * 0.06), bot_y - borde),
    ]
    draw.polygon(liquido, fill=(16, 185, 129, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
