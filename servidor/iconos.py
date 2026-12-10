import io
from PIL import Image, ImageDraw


def generar_icono_png(tamano: int = 192, maskable: bool = False) -> bytes:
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
