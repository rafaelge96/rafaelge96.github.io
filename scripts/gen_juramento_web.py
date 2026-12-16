#!/usr/bin/env python3
"""Imágenes de la página de Juramento (apps/juramento/img/) y su icono.

Nombres fijos (la página los enlaza así; no cambiarlos):
  móvil   603 x 1311  movil-01-hoy, movil-02-tarjeta, movil-03-la-cita,
                      movil-04-bienvenida, movil-05-dictado, movil-06-escucha,
                      movil-07-progreso
  tableta 1600 x 1200 tableta-01-civica, tableta-02-escucha   (iPad de lado)
  og      1200 x 630  og                                      (imagen al compartir)
  icono   512 x 512   assets/apps/juramento.png

Las capturas salen de la app de iOS (Apps/Juramento/diseno/capturas-ios/).
Cuando haya capturas nuevas con los mismos nombres de origen, basta con volver
a ejecutar el script. Recorte al centro hasta la proporción del hueco, Lanczos
y JPG progresivo de calidad 84. Requiere Pillow.

Uso:
  python3 scripts/gen_juramento_web.py [ruta-a-Apps/Juramento]
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
IMG = RAIZ / "apps" / "juramento" / "img"
ICONO_WEB = RAIZ / "assets" / "apps" / "juramento.png"
APP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "AndroidStudioProjects/Apps/Juramento"
CAPTURAS = APP / "diseno" / "capturas-ios"
ICONO = APP / "diseno" / "icono" / "tienda" / "icono-512.png"

TAM = {"movil": (603, 1311), "tableta": (1600, 1200)}
ORIGEN = {
    "movil-01-hoy": "iphone-hoy",
    "movil-02-tarjeta": "iphone-tarjeta",
    "movil-03-la-cita": "iphone-oida",
    "movil-04-bienvenida": "iphone-bienvenida",
    "movil-05-dictado": "iphone-dictado",
    "movil-06-escucha": "iphone-escucha",
    "movil-07-progreso": "iphone-progreso",
    "tableta-01-civica": "ipad-civica",
    "tableta-02-escucha": "ipad-escucha",
}

# Identidad «Tinta y turno» (diseno/tokens/tokens.json)
TINTA = (20, 33, 61)
TINTA_ALTA = (32, 52, 92)
AMBAR = (255, 183, 3)
CLARO = (243, 246, 250)
SUAVE = (185, 196, 216)


def fuente(tam: int, negrita: bool = True) -> ImageFont.FreeTypeFont:
    """HelveticaNeue.ttc: 0 = normal, 1 = negrita."""
    for ruta, i in (("/System/Library/Fonts/HelveticaNeue.ttc", 1 if negrita else 0),
                    ("/System/Library/Fonts/Helvetica.ttc", 1 if negrita else 0)):
        if Path(ruta).exists():
            return ImageFont.truetype(ruta, tam, index=i)
    return ImageFont.load_default()


def encajar(im: Image.Image, w: int, h: int) -> Image.Image:
    """Recorta al centro hasta la proporción w:h y reduce con Lanczos."""
    im = im.convert("RGB")
    iw, ih = im.size
    if iw / ih > w / h:
        nw = round(ih * w / h)
        im = im.crop(((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih))
    else:
        nh = round(iw * h / w)
        im = im.crop((0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh))
    return im.resize((w, h), Image.LANCZOS)


def guardar(im: Image.Image, nombre: str) -> None:
    ruta = IMG / f"{nombre}.jpg"
    im.save(ruta, "JPEG", quality=84, progressive=True, optimize=True)
    print(f"{ruta.relative_to(RAIZ)}  {im.size[0]}x{im.size[1]}  {ruta.stat().st_size // 1024} KB")


def redondear(im: Image.Image, radio: int) -> Image.Image:
    mascara = Image.new("L", im.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), radio, fill=255)
    salida = im.convert("RGBA")
    salida.putalpha(mascara)
    return salida


def og() -> Image.Image:
    w, h = 1200, 630
    im = Image.new("RGB", (w, h), TINTA)
    px = ImageDraw.Draw(im)
    # Fondo: degradado suave de tinta, más claro arriba a la derecha
    for y in range(h):
        t = y / h
        c = tuple(round(TINTA_ALTA[i] * (1 - t) + TINTA[i] * t) for i in range(3))
        px.line([(0, y), (w, y)], fill=c)
    # Perforación del turno, arriba y abajo
    for x in range(40, w - 40, 24):
        px.rounded_rectangle((x, 26, x + 12, 30), 2, fill=(63, 80, 118))
        px.rounded_rectangle((x, h - 30, x + 12, h - 26), 2, fill=(63, 80, 118))

    icono = Image.open(ICONO).convert("RGB").resize((132, 132), Image.LANCZOS)
    im.paste(redondear(icono, 30), (72, 92), redondear(icono, 30))
    px.text((226, 118), "Juramento", font=fuente(64), fill=CLARO)
    px.text((228, 192), "Examen de ciudadanía de EE. UU.", font=fuente(28, False), fill=SUAVE)

    y = 272
    for linea in ("Las 128 preguntas, el N-400", "y la entrevista con voz,", "en español."):
        px.text((72, y), linea, font=fuente(46), fill=CLARO)
        y += 58
    px.rounded_rectangle((72, 470, 300, 478), 4, fill=AMBAR)
    px.text((72, 500), "Un solo pago · Sin cuentas · Su voz no sale del teléfono",
            font=fuente(24, False), fill=SUAVE)

    # Captura del móvil a la derecha, cortada por abajo
    movil = encajar(Image.open(CAPTURAS / "iphone-tarjeta.png"), 330, 717)
    marco = Image.new("RGB", (346, 733), (9, 15, 28))
    marco.paste(movil, (8, 8))
    marco = redondear(marco, 46)
    im.paste(marco, (800, 70), marco)
    return im


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    for nombre, origen in ORIGEN.items():
        w, h = TAM[nombre.split("-")[0]]
        guardar(encajar(Image.open(CAPTURAS / f"{origen}.png"), w, h), nombre)
    guardar(og(), "og")
    Image.open(ICONO).convert("RGB").save(ICONO_WEB, optimize=True)
    print(f"{ICONO_WEB.relative_to(RAIZ)}  512x512")


if __name__ == "__main__":
    main()
