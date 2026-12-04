#!/usr/bin/env python3
"""Imágenes de la página de Mente Despierta (apps/mente-despierta/img/).

Nombres fijos (la página los enlaza así; no cambiarlos):
  móvil   603 x 1311  movil-01-hoy, movil-02-sopa, movil-03-parejas,
                      movil-04-informe, movil-05-widget, movil-06-premium
  tableta 1600 x 1000 tableta-01-hoy, tableta-02-sopa   (de lado)
  vídeo   1280 x 720  video                             (portada del vídeo)
  og      1200 x 630  og                                (solo en español)
Las del español van en img/ y las del inglés en img/en/.

Uso:
  # Provisionales (capturas de la 1.1.0 y huecos marcados PROVISIONAL):
  python3 scripts/gen_mente_despierta_web.py --provisional

  # Definitivas (M12), con las capturas crudas de M11, una por nombre:
  python3 scripts/gen_mente_despierta_web.py \
      es:movil-01-hoy=/ruta/hoy.png es:movil-02-sopa=/ruta/sopa.png ... \
      en:movil-01-hoy=/ruta/en/hoy.png ...
  # y después, para rehacer la imagen al compartir con la captura nueva:
  python3 scripts/gen_mente_despierta_web.py --og

La captura se recorta al centro hasta la proporción del hueco y se reduce con
Lanczos; JPG progresivo de calidad 84. Requiere Pillow.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
IMG = RAIZ / "apps" / "mente-despierta" / "img"
ICONO = RAIZ / "assets" / "apps" / "mente-despierta.png"
CAPTURAS = Path.home() / "capturas"

TAM = {
    "movil": (603, 1311),
    "tableta": (1600, 1000),
    "video": (1280, 720),
}
NOMBRES = [
    "movil-01-hoy", "movil-02-sopa", "movil-03-parejas",
    "movil-04-informe", "movil-05-widget", "movil-06-premium",
    "tableta-01-hoy", "tableta-02-sopa", "video",
]

# Identidad «Índigo y amanecer» (tokens de la app)
CIELO = [(63, 51, 192), (123, 63, 184), (194, 65, 12)]
CREMA = (255, 244, 232)
SELLO = (255, 210, 94)

LEXEND = Path.home() / "AndroidStudioProjects/Apps/MenteDespierta/sharedUI/src/commonMain/composeResources/font/lexend.ttf"
RESERVA = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf"]


def fuente(tam: int, peso: int = 700) -> ImageFont.FreeTypeFont:
    if LEXEND.exists():
        f = ImageFont.truetype(str(LEXEND), tam)
        try:
            f.set_variation_by_axes([peso])
        except Exception:
            pass
        return f
    for r in RESERVA:
        if Path(r).exists():
            return ImageFont.truetype(r, tam)
    return ImageFont.load_default()


def tam_de(nombre: str) -> tuple[int, int]:
    return TAM[nombre.split("-")[0]]


def cielo(w: int, h: int, vertical: bool = True) -> Image.Image:
    """Degradado índigo → violeta → alba, como la cabecera de la página."""
    im = Image.new("RGB", (w, h))
    px = im.load()
    n = h if vertical else w
    filas = []
    for i in range(n):
        t = i / max(1, n - 1)
        a, b, k = (CIELO[0], CIELO[1], t / .55) if t < .55 else (CIELO[1], CIELO[2], (t - .55) / .45)
        filas.append(tuple(round(a[c] + (b[c] - a[c]) * k) for c in range(3)))
    for y in range(h):
        for x in range(w):
            px[x, y] = filas[y if vertical else x]
    return im


def encajar(origen: Path, w: int, h: int) -> Image.Image:
    im = Image.open(origen).convert("RGB")
    sw, sh = im.size
    if sw / sh > w / h:  # sobra ancho
        nw = round(sh * w / h)
        im = im.crop(((sw - nw) // 2, 0, (sw - nw) // 2 + nw, sh))
    else:
        nh = round(sw * h / w)
        im = im.crop((0, (sh - nh) // 2, sw, (sh - nh) // 2 + nh))
    return im.resize((w, h), Image.LANCZOS)


def guardar(im: Image.Image, idioma: str, nombre: str) -> None:
    dest = (IMG if idioma == "es" else IMG / idioma) / f"{nombre}.jpg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=84, optimize=True, progressive=True)
    print(f"{dest.relative_to(RAIZ)}  {im.size[0]}x{im.size[1]}  {dest.stat().st_size // 1024} KB")


def banda(im: Image.Image) -> Image.Image:
    """Marca bien visible para que una provisional no se publique sin querer."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    alto = max(44, h // 22)
    d.rectangle((0, 0, w, alto), fill=(200, 20, 40))
    f = fuente(round(alto * .45))
    texto = "PROVISIONAL · se cambia en M11"
    tw = d.textlength(texto, font=f)
    d.text(((w - tw) / 2, alto * .26), texto, font=f, fill=(255, 255, 255))
    return im


def hueco(nombre: str, idioma: str) -> Image.Image:
    w, h = tam_de(nombre)
    im = cielo(w, h, vertical=h > w)
    d = ImageDraw.Draw(im)
    rotulos = {
        "es": {"movil-04-informe": "Informe semanal", "movil-05-widget": "Widget",
               "movil-06-premium": "Premium (muro)", "video": "Vídeo de la ficha"},
        "en": {"movil-04-informe": "Weekly report", "movil-05-widget": "Widget",
               "movil-06-premium": "Premium (paywall)", "video": "Store video"},
    }
    texto = rotulos[idioma].get(nombre, nombre)
    f = fuente(round(min(w, h) * .08))
    tw = d.textlength(texto, font=f)
    d.text(((w - tw) / 2, h * .46), texto, font=f, fill=CREMA)
    f2 = fuente(round(min(w, h) * .045), 400)
    t2 = "Captura pendiente" if idioma == "es" else "Screenshot pending"
    tw2 = d.textlength(t2, font=f2)
    d.text(((w - tw2) / 2, h * .46 + min(w, h) * .11), t2, font=f2, fill=SELLO)
    return banda(im)


def provisional() -> None:
    fuentes = {
        "es": {"movil-01-hoy": "mente-ios-iphone/01-hoy.png", "movil-02-sopa": "mente-ios-iphone/04-sopa.png",
               "movil-03-parejas": "mente-ios-iphone/05-parejas.png",
               "tableta-01-hoy": "mente-android-tablet/01-juegos.png", "tableta-02-sopa": "mente-android-tablet/02-sopa.png"},
        "en": {"movil-01-hoy": "mente-ios-iphone-en/01-hoy.png", "movil-02-sopa": "mente-ios-iphone-en/04-sopa.png",
               "movil-03-parejas": "mente-ios-iphone-en/05-parejas.png",
               "tableta-01-hoy": "mente-android-tablet-en/01-juegos.png", "tableta-02-sopa": "mente-android-tablet-en/02-sopa.png"},
    }
    for idioma in ("es", "en"):
        for nombre in NOMBRES:
            origen = fuentes[idioma].get(nombre)
            if origen and (CAPTURAS / origen).exists():
                im = banda(encajar(CAPTURAS / origen, *tam_de(nombre)))
            else:
                im = hueco(nombre, idioma)
            guardar(im, idioma, nombre)
    og()


def og() -> None:
    """1200x630: cielo, icono, título y la captura de Hoy en un móvil."""
    W, H = 1200, 630
    im = cielo(W, H, vertical=False)
    d = ImageDraw.Draw(im)
    icono = Image.open(ICONO).convert("RGBA").resize((96, 96), Image.LANCZOS)
    mascara = Image.new("L", (96, 96), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, 95, 95), 22, fill=255)
    im.paste(icono, (72, 84), mascara)
    d.text((186, 108), "Mente Despierta", font=fuente(40), fill=(255, 255, 255))
    titulo = ["Tres juegos al día", "para mantener", "la mente activa"]
    f = fuente(58, 800)
    for i, linea in enumerate(titulo):
        d.text((72, 230 + i * 70), linea, font=f, fill=(255, 255, 255))
    d.rounded_rectangle((72, 456, 72 + 64, 462), 3, fill=SELLO)
    d.text((72, 486), "Letra grande · Sin anuncios · Sin prisas", font=fuente(28, 500), fill=CREMA)

    hoy = Image.open(IMG / "movil-01-hoy.jpg").convert("RGB")
    ph = 560
    pw = round(ph * hoy.width / hoy.height)
    pantalla = hoy.resize((pw, ph), Image.LANCZOS)
    x, y = W - pw - 110, 70
    sombra = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sombra).rounded_rectangle((x - 6, y + 14, x + pw + 6, y + ph + 26), 40, fill=120)
    sombra = sombra.filter(ImageFilter.GaussianBlur(18))
    im.paste((20, 10, 60), (0, 0), sombra)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x - 8, y - 8, x + pw + 8, y + ph + 8), 38, fill=(13, 12, 24))
    m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1), 30, fill=255)
    im.paste(pantalla, (x, y), m)
    guardar(im, "es", "og")


def definitivas(pares: list[str]) -> None:
    for par in pares:
        clave, _, ruta = par.partition("=")
        idioma, _, nombre = clave.partition(":")
        if idioma not in ("es", "en") or nombre not in NOMBRES or not Path(ruta).exists():
            sys.exit(f"No entiendo «{par}»: usa es|en:<nombre>=<ruta existente>; nombres: {', '.join(NOMBRES)}")
        guardar(encajar(Path(ruta), *tam_de(nombre)), idioma, nombre)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--provisional"]:
        provisional()
    elif args == ["--og"]:
        og()
    elif args:
        definitivas(args)
    else:
        print(__doc__)
