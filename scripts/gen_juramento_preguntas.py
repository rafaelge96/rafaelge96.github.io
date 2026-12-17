#!/usr/bin/env python3
"""Las 128 preguntas de cívica de 2025 en inglés y español: página web y PDF.

Lee el contenido de la app Juramento (contenido/civica.json, con el texto
oficial de USCIS y la traducción propia) y genera:

  apps/juramento/preguntas/index.html                          página indexable
  apps/juramento/preguntas-ciudadania-2025-espanol-ingles.pdf  PDF tamaño Carta
  apps/juramento/img/og-preguntas.jpg                          imagen al compartir

El PDF se imprime con Chrome sin interfaz (Roboto Flex, la letra de la app) y el
índice de la portada se rellena en una segunda pasada con las páginas reales.

Uso:
  python3 scripts/gen_juramento_preguntas.py [ruta-a-Juramento]
"""
from __future__ import annotations

import html
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
APP = Path(_ARGS[0]).expanduser() if _ARGS else Path.home() / "AndroidStudioProjects/Apps/Juramento"
CIVICA = APP / "contenido/civica.json"
FUENTE = APP / "androidApp/src/main/res/font/roboto_flex.ttf"
DESTINO = RAIZ / "apps/juramento"
PDF_NOMBRE = "preguntas-ciudadania-2025-espanol-ingles.pdf"
URL_BASE = "https://rafaelge96.github.io/apps/juramento/"
URL_PAGINA = URL_BASE + "preguntas/"
URL_PDF = URL_BASE + PDF_NOMBRE
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FECHA = "16 de diciembre de 2026"
FECHA_ISO = "2026-12-16"
VCSS = "1"

# Retoques de la traducción propia (nunca del inglés oficial): trato de usted.
RETOQUES_ES = {
    "Consulta el nombre en uscis.gov/citizenship/testupdates":
        "Consulte el nombre en uscis.gov/citizenship/testupdates",
}

# Retoques de la revisión del 16-dic-2026 (español de EE. UU. y México, más fiel al inglés).
# Clave: número de pregunta; "p" cambia la pregunta y "r" las respuestas por posición.
RETOQUES_PREGUNTA = {
    15: {"p": "Hay tres ramas del gobierno. ¿Por qué?"},
    16: {"p": "Nombre las tres ramas del gobierno."},
    17: {"p": "¿De qué rama del gobierno está a cargo el presidente de los Estados Unidos?", "r": {0: "Rama ejecutiva"}},
    18: {"r": {2: "Rama legislativa"}},
    41: {"r": {0: "Firma los proyectos de ley para convertirlos en ley", 4: "Jefe de la diplomacia"}},
    43: {"p": "¿Quién firma los proyectos de ley para convertirlos en ley?"},
    46: {"p": "La rama ejecutiva tiene muchas partes. Nombre una."},
    49: {"r": {1: "Es una solución intermedia entre la elección popular del presidente y la elección por el Congreso."}},
    50: {"p": "¿Cuál es una parte de la rama judicial?"},
    51: {"p": "¿Qué hace la rama judicial?"},
    59: {"r": {0: "Proveer escuelas y educación", 1: "Proveer protección (policía)", 2: "Proveer seguridad (bomberos)"}},
    60: {"p": "¿Cuál es el propósito de la Enmienda 10?"},
    63: {"r": {1: "No hay que pagar (un impuesto electoral) para votar."}},
    65: {"r": {3: "Libertad de hacer peticiones al gobierno"}},
    72: {"r": {2: "Hace que el reclutamiento sea justo, si llega a hacer falta"}},
    74: {"p": "¿Quiénes vivían en América antes de que llegaran los europeos?"},
    75: {"p": "¿Qué grupo de personas fue llevado a la fuerza y vendido como esclavos?"},
    77: {"r": {2: "Soldados británicos se alojaban en las casas de los estadounidenses (alojamiento, acuartelamiento)"}},
    104: {"r": {0: "El crac de 1929"}},
    107: {"r": {3: "Firmó la Ley Federal de Carreteras de 1956 (creó el sistema de carreteras interestatales)"}},
    115: {"r": {
        1: "Terroristas secuestraron dos aviones y los estrellaron contra el World Trade Center en la ciudad de Nueva York",
        2: "Terroristas secuestraron un avión y lo estrellaron contra el Pentágono en Arlington, Virginia",
        3: "Terroristas secuestraron un avión dirigido originalmente contra Washington, D.C., que se estrelló en un campo de Pensilvania"}},
    118: {"r": {0: "Foco (bombilla eléctrica)", 1: "Automóvil (carros, motor de combustión interna)", 4: "Línea de ensamblaje"}},
}

# Bloques del M-1778 (09/25), con sus títulos oficiales.
BLOQUES = [
    # id, tema es, tema en, letra, título es, título en, desde, hasta
    ("principios", "Gobierno de EE. UU.", "American Government", "A", "Principios del gobierno",
     "Principles of American Government", 1, 15),
    ("sistema", "Gobierno de EE. UU.", "American Government", "B", "Sistema de gobierno",
     "System of Government", 16, 62),
    ("derechos", "Gobierno de EE. UU.", "American Government", "C", "Derechos y responsabilidades",
     "Rights and Responsibilities", 63, 72),
    ("colonia", "Historia de EE. UU.", "American History", "A", "La colonia y la independencia",
     "Colonial Period and Independence", 73, 89),
    ("siglo-xix", "Historia de EE. UU.", "American History", "B", "El siglo XIX",
     "1800s", 90, 99),
    ("historia-reciente", "Historia de EE. UU.", "American History", "C",
     "Historia reciente y otros datos históricos importantes",
     "Recent American History and Other Important Historical Information", 100, 118),
    ("simbolos", "Símbolos y días festivos", "Symbols and Holidays", "A", "Símbolos", "Symbols", 119, 124),
    ("festivos", "Símbolos y días festivos", "Symbols and Holidays", "B", "Días festivos", "Holidays", 125, 128),
]

FUENTES = [
    ("Preguntas y respuestas en inglés", "USCIS, «128 Civics Questions and Answers (2025 version)», M-1778 (09/25)",
     "https://www.uscis.gov/sites/default/files/document/questions-and-answers/2025-Civics-Test-128-Questions-and-Answers.pdf"),
    ("Cómo es el examen de 2025 y a quién le toca", "USCIS, «2025 Civics Test» (actualizada el 17 de septiembre de 2025) y «Study for the Test»",
     "https://www.uscis.gov/citizenship-resource-center/naturalization-test-and-study-resources/2025-civics-test"),
    ("Exenciones 50/20 y 55/15, y 65/20", "USCIS, «Exceptions and Accommodations» (actualizada el 9 de enero de 2026)",
     "https://www.uscis.gov/citizenship/exceptions-and-accommodations"),
    ("Respuestas que cambian con las elecciones y los nombramientos", "USCIS, «Check for Test Updates» (actualizada el 18 de septiembre de 2025)",
     "https://www.uscis.gov/citizenship/testupdates"),
]

# Preguntas que dependen de dónde vive y de quién ocupa el cargo.
LOCALES = [
    (23, "Uno de los dos senadores federales de su estado.",
     "senate.gov/senators/senators-contact.htm", "https://www.senate.gov/senators/senators-contact.htm",
     "En D.C. o en un territorio: diga que no tiene senadores federales."),
    (29, "Depende de su distrito, no solo del estado.",
     "house.gov/representatives/find-your-representative",
     "https://www.house.gov/representatives/find-your-representative",
     "En un territorio con delegado o comisionado residente sin voto: puede decir su nombre."),
    (61, "El gobernador de su estado.",
     "usa.gov/states-and-territories", "https://www.usa.gov/states-and-territories",
     "En D.C.: diga que no tiene gobernador."),
    (62, "La capital de su estado.",
     "usa.gov/states-and-territories", "https://www.usa.gov/states-and-territories",
     "En D.C.: no es un estado y no tiene capital. En un territorio: la capital del territorio."),
]
FEDERALES = [
    (30, "Presidente de la Cámara de Representantes (Speaker of the House)"),
    (38, "Presidente de los Estados Unidos"),
    (39, "Vicepresidente de los Estados Unidos"),
    (57, "Presidente de la Corte Suprema (Chief Justice of the United States)"),
]

def e(texto) -> str:
    """Escapa para HTML y une «EE. UU.» y «D. C.» para que no se partan."""
    texto = str(texto).replace("EE. UU.", "EE.\u00a0UU.")
    return html.escape(texto)


AST = "\u00a0*"  # el asterisco no se queda solo en una línea


def cargar() -> dict:
    datos = json.loads(CIVICA.read_text(encoding="utf-8"))
    preguntas = datos["preguntas"]
    assert len(preguntas) == 128 and [p["numero"] for p in preguntas] == list(range(1, 129))
    assert sum(p["asterisco"] for p in preguntas) == 20
    for p in preguntas:
        assert len(p["respuestas"]) == len(p["respuestasEs"]), p["numero"]
        p["respuestasEs"] = [RETOQUES_ES.get(r, r) for r in p["respuestasEs"]]
        retoque = RETOQUES_PREGUNTA.get(p["numero"], {})
        if "p" in retoque:
            p["preguntaEs"] = retoque["p"]
        for i, texto in retoque.get("r", {}).items():
            assert i < len(p["respuestasEs"]), (p["numero"], i)
            p["respuestasEs"][i] = texto
    reglas = datos["reglas"]["examen2025"]
    assert (reglas["preguntas"], reglas["aprobar"], reglas["suspender"], reglas["banco"]) == (20, 12, 9, 128)
    return datos


def asteriscos(preguntas) -> list[int]:
    return [p["numero"] for p in preguntas if p["asterisco"]]


def lista_html(items: list[str], lang: str | None = None) -> str:
    clase = ' class="larga"' if len(items) > 8 else ""
    attr = f' lang="{lang}"' if lang else ""
    return f"<ul{clase}{attr}>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>"


def nota_html(p, lang_en=True) -> str:
    if not p["nota"]:
        return ""
    if lang_en:
        return f'<p class="nota-of" lang="en">{e(p["nota"])}</p>'
    return '<p class="nota-of">Lista completa de tribus en bia.gov.</p>'


# ---------------------------------------------------------------- página web

CSS_WEB = """
:root{--tinta:#14213d;--suave:#3f4b66;--fondo:#f3f6fa;--superficie:#fff;--alta:#e4eaf3;--linea:#cbd4e2;
--ambar:#ffb703;--ambar-texto:#7a5200;--sello-texto:#0a6b55;--max:1080px;color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--tinta:#e9eef6;--suave:#b7c2d5;--fondo:#0b1220;--superficie:#131c2e;
--alta:#1c2840;--linea:#2b3852;--ambar-texto:#ffc53d;--sello-texto:#5fddba}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-padding-top:16px}
body{margin:0;background:var(--superficie);color:var(--tinta);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:19px;line-height:1.55;-webkit-font-smoothing:antialiased}
a{color:var(--sello-texto);text-underline-offset:2px}
.saltar{position:absolute;left:-999px;top:8px;background:var(--ambar);color:#14213d;padding:8px 14px;border-radius:12px;font-weight:700;z-index:9}
.saltar:focus{left:8px}
.cabecera{background:linear-gradient(160deg,#20345c 0%,#14213d 60%);color:#f3f6fa;position:relative}
.cabecera::before,.cabecera::after{content:"";position:absolute;left:24px;right:24px;height:3px;background:repeating-linear-gradient(90deg,#3f5076 0 12px,transparent 12px 24px)}
.cabecera::before{top:18px}.cabecera::after{bottom:18px}
.cabecera a{color:#ffc53d}
.portada{max-width:var(--max);margin:0 auto;padding:52px 24px 64px;display:grid;grid-template-columns:1.45fr .8fr;gap:40px;align-items:center}
.muestra{margin:0;justify-self:center}.muestra img{display:block;width:100%;max-width:290px;border-radius:6px;box-shadow:0 18px 44px rgba(0,0,0,.45);transform:rotate(2deg)}
.muestra figcaption{font-size:15px;color:#b9c4d8;text-align:center;margin-top:16px}
.migas{font-size:16px;color:#b9c4d8;margin:0 0 18px}.migas a{color:#dfe6f1}
h1{font-size:42px;line-height:1.12;margin:0 0 14px;font-weight:800;letter-spacing:-.01em;max-width:24ch}
.filete{width:64px;height:6px;border-radius:3px;background:var(--ambar);margin:0 0 20px}
.lema{font-size:20px;color:#dfe6f1;margin:0 0 24px;max-width:58ch}
.descarga{display:inline-flex;align-items:center;gap:12px;background:var(--ambar);color:#14213d!important;text-decoration:none;font-weight:800;font-size:20px;padding:16px 26px;border-radius:999px;min-height:64px;box-shadow:0 8px 24px rgba(0,0,0,.3)}
.descarga:hover,.descarga:focus-visible{background:#ffc53d}
.descarga:focus-visible{outline:3px solid #fff;outline-offset:3px}
.descarga svg{flex:none}
.detalle{font-size:16px;color:#dfe6f1;margin:12px 0 0}
.aviso-portada{margin-top:20px;padding:12px 16px;border-radius:16px;border:1px solid #3f5076;background:rgba(255,255,255,.06);font-size:16px;color:#dfe6f1;max-width:62ch}
main{display:block}
.bloque{max-width:var(--max);margin:0 auto;padding:56px 24px}
.banda{background:var(--fondo);border-top:1px solid var(--linea);border-bottom:1px solid var(--linea)}
h2{font-size:30px;line-height:1.2;margin:0 0 14px}
.intro{color:var(--suave);margin:0 0 24px;max-width:64ch}
.cifras{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:0 0 24px;padding:0;list-style:none}
.cifras li{background:var(--superficie);border:1px solid var(--linea);border-radius:22px;padding:18px 20px}
.cifras b{display:block;font-family:ui-monospace,"SF Mono","Roboto Mono",Menlo,monospace;font-size:38px;line-height:1.1;color:var(--ambar-texto)}
.cifras span{font-size:17px;color:var(--suave)}
.reglas{margin:0;padding-left:22px;max-width:70ch}.reglas li{margin-bottom:10px}
.dos{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.caja{background:var(--superficie);border:1px solid var(--linea);border-radius:22px;padding:22px 24px}
.caja h3{margin:0 0 10px;font-size:21px}
.caja p,.caja li{font-size:17px;color:var(--suave)}.caja p{margin:0 0 10px}.caja ul{margin:0;padding-left:20px}
table.locales{width:100%;border-collapse:collapse;font-size:17px}
table.locales th,table.locales td{text-align:left;vertical-align:top;padding:10px 8px;border-bottom:1px dashed var(--linea)}
table.locales small{font-size:16px;color:var(--suave)}
table.locales th{font-size:14px;text-transform:uppercase;letter-spacing:.08em;color:var(--suave)}
.indice{display:grid;grid-template-columns:repeat(2,1fr);gap:10px 28px;margin:0;padding:0;list-style:none}
.indice a{display:flex;justify-content:space-between;gap:12px;padding:12px 16px;border:1px solid var(--linea);border-radius:16px;text-decoration:none;color:var(--tinta);background:var(--superficie);min-height:56px;align-items:center}
.indice a:hover,.indice a:focus-visible{border-color:var(--tinta)}
.indice small{color:var(--suave);font-family:ui-monospace,"SF Mono","Roboto Mono",Menlo,monospace;font-size:15px;white-space:nowrap}
.ast{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.ast a{display:inline-flex;min-width:56px;min-height:48px;align-items:center;justify-content:center;border-radius:14px;background:#14213d;color:#ffb703;font-family:ui-monospace,"SF Mono","Roboto Mono",Menlo,monospace;font-weight:700;text-decoration:none;font-size:17px}
.ast a:focus-visible{outline:3px solid var(--ambar);outline-offset:2px}
.tema{font-size:14px;font-weight:700;text-transform:uppercase;letter-spacing:.09em;color:var(--suave);margin:0 0 6px}
.cab-bloque{border-top:6px solid var(--ambar);padding-top:18px;margin:0 0 8px}
.cab-bloque h2{margin:0}
.cab-bloque .en{display:block;font-size:18px;font-weight:600;color:var(--suave);margin-top:4px}
.preguntas{list-style:none;margin:0;padding:0}
.pregunta{display:grid;grid-template-columns:96px 1fr 1fr;gap:8px 28px;padding:22px 0;border-bottom:2px dashed var(--linea)}
.pregunta:last-child{border-bottom:0}
.pregunta>div{min-width:0}.pregunta li,.pregunta h3{overflow-wrap:break-word}
.turno{align-self:start;display:inline-block;font-family:ui-monospace,"SF Mono","Roboto Mono",Menlo,monospace;font-size:15px;font-weight:600;letter-spacing:.06em;background:#14213d;color:#f3f6fa;padding:4px 10px;border-radius:10px;text-align:center;text-decoration:none}
.turno em{font-style:normal;color:#ffb703}
.marca65{display:block;margin-top:8px;font-size:14px;font-weight:700;color:var(--ambar-texto);text-align:center}
.pregunta h3{font-size:21px;line-height:1.35;margin:0 0 8px;font-weight:700}
.pregunta .es h3{font-size:18px;font-weight:600;color:var(--suave)}
.pregunta ul{margin:0;padding-left:20px;list-style:disc}
.pregunta li{margin-bottom:3px}
.pregunta .en li{font-size:19px}
.pregunta .es li{font-size:17px;color:var(--suave)}
.pregunta ul.larga{columns:2;column-gap:28px;padding-left:0}.pregunta ul.larga li{margin-left:20px}
.nota-of{font-size:16px;color:var(--suave);margin:8px 0 0}
.etq{font-size:13px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--suave);margin:0 0 4px}
.arriba{display:inline-block;margin-top:18px;font-size:16px}
.pdf-fin{display:flex;flex-wrap:wrap;gap:20px;align-items:center;justify-content:space-between}
.pdf-fin .descarga{box-shadow:none}
.app{display:flex;gap:18px;align-items:center}
.app img{width:64px;height:64px;border-radius:16px;flex:none}
.app p{margin:0;font-size:17px;color:var(--suave)}
.fuentes{margin:0;padding-left:20px;font-size:17px;color:var(--suave)}.fuentes li{margin-bottom:6px}
footer{background:var(--fondo);border-top:1px solid var(--linea)}
footer div{max-width:var(--max);margin:0 auto;padding:28px 24px 40px;display:flex;flex-wrap:wrap;gap:10px 28px;font-size:16px;color:var(--suave)}
@media (max-width:860px){.portada{grid-template-columns:1fr}.muestra{display:none}h1{font-size:33px}.cifras{grid-template-columns:repeat(2,1fr)}.dos,.indice{grid-template-columns:1fr}
.pregunta{grid-template-columns:1fr;gap:10px}.pregunta .turno{justify-self:start}.marca65{display:inline;margin:0 0 0 10px}
.pregunta .es{border-left:4px solid var(--alta);padding-left:14px}}
table.locales a{overflow-wrap:anywhere}
@media (max-width:600px){table.locales thead{display:none}table.locales tr{display:block;padding:10px 0;border-bottom:1px dashed var(--linea)}
table.locales td{display:block;border:0;padding:2px 0}table.locales td:first-child::before{content:"Pregunta "}}
@media (max-width:420px){.pregunta ul.larga{columns:1}.descarga{font-size:18px;padding:14px 20px}table.locales{font-size:16px}}
@media print{.cabecera,.descarga,.indice,footer,.saltar{display:none}}
"""

ICONO_DESCARGA = ('<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
                  '<path fill="currentColor" d="M11 3h2v10.17l3.59-3.58L18 11l-6 6-6-6 1.41-1.41L11 13.17V3zM5 19h14v2H5z"/></svg>')


def pagina_web(datos: dict, peso_pdf: str, paginas_pdf: int) -> str:
    preguntas = datos["preguntas"]
    por_numero = {p["numero"]: p for p in preguntas}
    ast = asteriscos(preguntas)

    def boton(texto: str) -> str:
        return (f'<a class="descarga" href="../{PDF_NOMBRE}" download type="application/pdf">{ICONO_DESCARGA}'
                f'<span>{texto}</span></a>')

    # JSON-LD: tarjetas de estudio (Quiz con preguntas «Flashcard») y migas.
    def texto_respuesta(p):
        return "; ".join(p["respuestas"])

    quiz = {
        "@context": "https://schema.org",
        "@type": "Quiz",
        "name": "128 preguntas del examen de cívica de ciudadanía de EE. UU. (2025), en inglés y español",
        "about": {"@type": "Thing", "name": "Examen de cívica para la naturalización de EE. UU. (versión 2025)"},
        "inLanguage": ["en", "es"],
        "educationalLevel": "Adultos",
        "educationalAlignment": [
            {"@type": "AlignmentObject", "alignmentType": "educationalSubject",
             "targetName": "Educación cívica de EE. UU. (gobierno e historia)"},
            {"@type": "AlignmentObject", "alignmentType": "educationalLevel",
             "targetName": "Educación de adultos: prueba de naturalización de USCIS"},
        ],
        "isBasedOn": FUENTES[0][2],
        "url": URL_PAGINA,
        "author": {"@type": "Person", "name": "Rafael González Escobar"},
        "hasPart": [
            {
                "@type": "Question",
                "eduQuestionType": "Flashcard",
                "name": f"Pregunta {p['numero']}",
                "text": f"{p['pregunta']} ({p['preguntaEs']})",
                "acceptedAnswer": {"@type": "Answer", "text": texto_respuesta(p) + " (" + "; ".join(p["respuestasEs"]) + ")"},
            }
            for p in preguntas
        ],
    }
    migas = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Juramento", "item": URL_BASE},
            {"@type": "ListItem", "position": 2, "name": "Las 128 preguntas", "item": URL_PAGINA},
        ],
    }
    documento = {
        "@context": "https://schema.org",
        "@type": "DigitalDocument",
        "name": "Las 128 preguntas de cívica de 2025 en inglés y español (PDF)",
        "encodingFormat": "application/pdf",
        "url": URL_PDF,
        "inLanguage": ["en", "es"],
        "isAccessibleForFree": True,
        "isBasedOn": FUENTES[0][2],
        "author": {"@type": "Person", "name": "Rafael González Escobar"},
        "dateModified": FECHA_ISO,
    }
    ld = "\n".join(
        '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"
        for o in (quiz, migas, documento)
    )

    indice = "".join(
        f'<li><a href="#{b[0]}"><span>{b[3]}. {e(b[4])}</span><small>{b[6]}–{b[7]}</small></a></li>' for b in BLOQUES
    )
    ast_links = "".join(f'<li><a href="#pregunta-{n}" aria-label="Pregunta {n}">{n}</a></li>' for n in ast)

    filas_locales = "".join(
        f"<tr><td><a href=\"#pregunta-{n}\">{n}</a></td><td>{e(por_numero[n]['preguntaEs'])}<br><small>{e(que)} {e(nota)}</small></td>"
        f'<td><a href="{url}" rel="noopener">{e(txt)}</a></td></tr>'
        for n, que, txt, url, nota in LOCALES
    )
    filas_fed = "".join(
        f'<tr><td><a href="#pregunta-{n}">{n}</a></td><td>{e(que)}</td>'
        f'<td><a href="https://www.uscis.gov/citizenship/testupdates" rel="noopener">uscis.gov/citizenship/testupdates</a></td></tr>'
        for n, que in FEDERALES
    )

    bloques_html = []
    tema_anterior = None
    for bid, tema_es, tema_en, letra, tit_es, tit_en, desde, hasta in BLOQUES:
        items = []
        for n in range(desde, hasta + 1):
            p = por_numero[n]
            m65 = '<span class="marca65">* 65/20</span>' if p["asterisco"] else ""
            items.append(
                f'<li class="pregunta" id="pregunta-{n}">'
                f'<div><a class="turno" href="#pregunta-{n}" aria-label="Pregunta {n}">N.º&nbsp;<em>{n:03d}</em></a>{m65}</div>'
                f'<div class="en" lang="en"><h3>{e(p["pregunta"])}{AST if p["asterisco"] else ""}</h3>{lista_html(p["respuestas"])}{nota_html(p)}</div>'
                f'<div class="es"><p class="etq">En español (no oficial)</p><h3>{e(p["preguntaEs"])}</h3>{lista_html(p["respuestasEs"])}{nota_html(p, False)}</div>'
                f"</li>"
            )
        tema = f'<p class="tema">{e(tema_es)} · <span lang="en">{e(tema_en)}</span></p>' if tema_es != tema_anterior else '<p class="tema">' + e(tema_es) + "</p>"
        tema_anterior = tema_es
        bloques_html.append(
            f'<section class="bloque" id="{bid}" aria-labelledby="t-{bid}">'
            f'<div class="cab-bloque">{tema}<h2 id="t-{bid}">{letra}. {e(tit_es)}'
            f'<span class="en" lang="en">{letra}: {e(tit_en)} · {desde}–{hasta}</span></h2></div>'
            f'<ol class="preguntas" start="{desde}">{"".join(items)}</ol>'
            f'<a class="arriba" href="#indice">Volver al índice</a></section>'
        )

    fuentes_html = "".join(f'<li>{e(d)}: <a href="{u}" rel="noopener">{e(c)}</a>.</li>' for d, c, u in FUENTES)
    titulo = "128 preguntas del examen de ciudadanía 2025 en español e inglés (PDF gratis)"
    descripcion = ("Las 128 preguntas de cívica del examen de ciudadanía 2025 con las respuestas oficiales de USCIS en inglés "
                   "y su traducción al español. PDF gratis para imprimir, y lo que cambia: 20 preguntas, 12 aciertos.")

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}" />
<meta name="theme-color" content="#14213D" />
<link rel="canonical" href="{URL_PAGINA}" />
<meta property="og:type" content="article" />
<meta property="og:locale" content="es_US" />
<meta property="og:site_name" content="Juramento" />
<meta property="og:url" content="{URL_PAGINA}" />
<meta property="og:title" content="Las 128 preguntas del examen de ciudadanía 2025, en español e inglés" />
<meta property="og:description" content="Respuestas oficiales de USCIS en inglés con su traducción al español. PDF gratis para imprimir." />
<meta property="og:image" content="{URL_BASE}img/og-preguntas.jpg" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="Las 128 preguntas del examen de ciudadanía 2025 en español e inglés, PDF gratis" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="icon" type="image/png" href="../../../assets/apps/juramento.png" />
<link rel="apple-touch-icon" href="../../../assets/apps/juramento.png" />
<link rel="alternate" type="application/pdf" href="../{PDF_NOMBRE}" title="PDF de las 128 preguntas" />
{ld}
<style>{CSS_WEB}</style>
</head>
<body>
<a class="saltar" href="#indice">Saltar al índice de preguntas</a>
<header class="cabecera">
  <div class="portada">
    <div>
    <p class="migas"><a href="../">Juramento</a> › Las 128 preguntas</p>
    <h1>Las 128 preguntas del examen de ciudadanía 2025, en español e inglés</h1>
    <div class="filete"></div>
    <p class="lema">Las respuestas oficiales de USCIS en inglés, tal cual, con la traducción al español al lado. Para leerlas aquí o imprimirlas.</p>
    {boton("Descargue gratis el PDF")}
    <p class="detalle">PDF tamaño Carta · {paginas_pdf} páginas · {peso_pdf} · sin registrarse</p>
    <p class="aviso-portada">Guía independiente. No es un sitio web del Gobierno de EE.&nbsp;UU. ni de USCIS. En la entrevista cuenta el inglés; la traducción es nuestra y no es oficial.</p>
    </div>
    <figure class="muestra"><img src="../img/pdf-muestra.jpg" alt="Una página del PDF: cada pregunta con su número, el inglés oficial a la izquierda y el español a la derecha" width="660" height="854" /><figcaption>Así es por dentro</figcaption></figure>
  </div>
</header>

<main id="contenido">
  <section class="banda" id="que-cambia" aria-labelledby="t-cambia">
    <div class="bloque">
      <h2 id="t-cambia">Lo que cambia con el examen de 2025</h2>
      <p class="intro">Le toca este examen si presentó el formulario N-400 el <b>20 de octubre de 2025 o después</b>. Si lo presentó antes, le toca el de 2008, con otras 100 preguntas.</p>
      <ul class="cifras">
        <li><b>128</b><span>preguntas para estudiar (antes, 100)</span></li>
        <li><b>20</b><span>le puede hacer el oficial (antes, 10)</span></li>
        <li><b>12</b><span>aciertos para aprobar (antes, 6)</span></li>
        <li><b>9</b><span>respuestas incorrectas y no aprueba (antes, 5)</span></li>
      </ul>
      <ul class="reglas">
        <li>Es un examen oral: el oficial pregunta en inglés y usted contesta en voz alta. Deja de preguntar cuando llega a 12 respuestas correctas o a 9 incorrectas.</li>
        <li>USCIS sabe que puede haber otras respuestas correctas, pero recomienda contestar con las de su lista, que son las de esta página.</li>
        <li>En las preguntas sobre cargos (presidente, gobernador, senadores…) se responde con quien ocupe el cargo el día de su entrevista.</li>
      </ul>
    </div>
  </section>

  <section class="bloque" id="casos" aria-labelledby="t-casos">
    <h2 id="t-casos">Si tiene 50, 55 o 65 años o más</h2>
    <div class="dos">
      <div class="caja">
        <h3>65/20: solo las 20 con asterisco</h3>
        <p>Si al presentar el N-400 tiene 65 años o más y lleva 20 años o más como residente permanente, estudia solo las 20 preguntas marcadas con asterisco (*). El oficial le hace 10 y necesita 6 bien. Puede hacer el examen en el idioma que elija.</p>
        <ul class="ast" aria-label="Las 20 preguntas con asterisco">{ast_links}</ul>
      </div>
      <div class="caja">
        <h3>50/20 y 55/15: cívica en su idioma</h3>
        <p>Si al presentar el N-400 tenía 50 años o más y 20 de residente permanente, o 55 y 15, no hace el examen de inglés, pero sí el de cívica. Puede hacerlo en su idioma, con un intérprete que usted lleva a la entrevista y que hable bien inglés y su idioma.</p>
        <p>¿No sabe cuál es su caso? Consúltelo en <a href="https://www.uscis.gov/citizenship/exceptions-and-accommodations" rel="noopener">uscis.gov</a> o pregunte a un abogado o a un representante acreditado.</p>
      </div>
    </div>
  </section>

  <section class="banda" id="donde-vive" aria-labelledby="t-donde">
    <div class="bloque">
      <h2 id="t-donde">Las respuestas que dependen de dónde vive</h2>
      <p class="intro">Estas respuestas cambian según su estado o con las elecciones y los nombramientos, así que no las ponemos: búsquelas en el sitio web oficial poco antes de la entrevista. Tras las elecciones de noviembre de 2026 pueden cambiar varias.</p>
      <div class="caja">
        <table class="locales">
          <thead><tr><th scope="col">N.º</th><th scope="col">Pregunta</th><th scope="col">Dónde buscarlo</th></tr></thead>
          <tbody>{filas_locales}{filas_fed}</tbody>
        </table>
      </div>
    </div>
  </section>

  <section class="bloque" id="indice" aria-labelledby="t-indice">
    <h2 id="t-indice">Las 128 preguntas, por temas</h2>
    <p class="intro">Inglés oficial a la izquierda y español a la derecha (en el teléfono, debajo). Las marcadas con * son las de 65/20.</p>
    <ul class="indice">{indice}</ul>
  </section>

  {"".join(bloques_html)}

  <section class="banda" id="pdf" aria-labelledby="t-pdf">
    <div class="bloque">
      <div class="pdf-fin">
        <div>
          <h2 id="t-pdf">Lléveselas impresas</h2>
          <p class="intro" style="margin:0">Las 128 en inglés y español, lo que cambia en 2025 y una hoja para anotar las respuestas de su estado.</p>
        </div>
        {boton("Descargar el PDF gratis")}
      </div>
    </div>
  </section>

  <section class="bloque" id="app" aria-labelledby="t-app">
    <h2 id="t-app">Para practicar en voz alta</h2>
    <div class="app">
      <img src="../../../assets/apps/juramento.png" alt="" width="64" height="64" loading="lazy" />
      <p>Juramento es nuestra app para practicar la entrevista: el oficial pregunta con voz y usted contesta hablando. <a href="../">Conocer Juramento</a>.</p>
    </div>
    <h2 style="margin-top:48px;font-size:24px">Fuentes</h2>
    <ul class="fuentes">{fuentes_html}</ul>
    <p class="intro" style="margin-top:16px;font-size:17px">El texto en inglés es de USCIS y es de dominio público. La traducción al español es de RGE Studios y no es oficial. Revisado el {FECHA}. ¿Encontró un error? Escríbanos a <a href="mailto:rgescobar.studios@gmail.com">rgescobar.studios@gmail.com</a>.</p>
  </section>
</main>

<footer>
  <div>
    <span>© Rafael González Escobar · No es un sitio web del Gobierno de EE.&nbsp;UU. ni de USCIS</span>
    <a href="../">Juramento</a>
    <a href="../privacidad.html">Privacidad</a>
    <a href="../terminos.html">Condiciones de uso</a>
    <a href="mailto:rgescobar.studios@gmail.com">Contacto</a>
  </div>
</footer>
</body>
</html>
"""


# ---------------------------------------------------------------- PDF

def qr_svg(url: str, lado_pt: float = 120) -> str:
    from reportlab.graphics import renderSVG
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing

    w = QrCodeWidget(url, barLevel="M", barBorder=2)
    x0, y0, x1, y1 = w.getBounds()
    d = Drawing(lado_pt, lado_pt, transform=[lado_pt / (x1 - x0), 0, 0, lado_pt / (y1 - y0), 0, 0])
    d.add(w)
    svg = renderSVG.drawToString(d)
    return svg[svg.index("<svg"):]


def css_pdf() -> str:
    return f"""
@font-face{{font-family:"Roboto Flex";src:url("{FUENTE.as_uri()}") format("truetype");font-weight:100 1000;font-stretch:25% 151%}}
@page{{size:letter;margin:0.55in 0.6in 0.72in 0.6in;
  @bottom-left{{content:"Las 128 preguntas de cívica (2025) · Inglés: USCIS M-1778 (09/25) · Español: traducción no oficial";font:400 8pt "Roboto Flex";color:#3f4b66}}
  @bottom-right{{content:"Página " counter(page) " de " counter(pages);font:600 8pt "Roboto Flex";color:#3f4b66}}}}
@page portada{{margin-bottom:0.5in;@bottom-left{{content:none}}@bottom-right{{content:none}}}}
*{{box-sizing:border-box}}
html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{margin:0;font-family:"Roboto Flex",sans-serif;color:#14213d;font-size:11pt;line-height:1.4}}
a{{color:#0a6b55;text-decoration:none}}
.hoja{{break-after:page}}
.portada{{page:portada}}
.cab{{background:#14213d;color:#f3f6fa;border-radius:16pt;padding:18pt 24pt 16pt;position:relative}}
.cab .perf{{height:2pt;background:repeating-linear-gradient(90deg,#3f5076 0 9pt,transparent 9pt 18pt);margin:0 0 12pt}}
.cab .perf.b{{margin:12pt 0 0}}
.marca{{font-size:10pt;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#b9c4d8;margin:0 0 10pt}}
h1{{font-size:26pt;line-height:1.08;font-weight:800;font-stretch:118%;margin:0 0 8pt}}
.sub{{font-size:14pt;color:#dfe6f1;margin:0 0 4pt}}
.sub-en{{font-size:11pt;color:#b9c4d8;margin:0}}
.filete{{width:46pt;height:5pt;border-radius:3pt;background:#ffb703;margin:12pt 0 12pt}}
.cuadros{{display:grid;grid-template-columns:repeat(4,1fr);gap:9pt;margin:12pt 0 0}}
.cuadros div{{border:1pt solid #cbd4e2;border-radius:12pt;padding:7pt 10pt}}
.cuadros b{{display:block;font-size:21pt;line-height:1;font-weight:800;font-variant-numeric:tabular-nums;color:#7a5200}}
.cuadros span{{font-size:9.5pt;color:#3f4b66}}
h2{{font-size:17pt;line-height:1.15;font-weight:800;font-stretch:112%;margin:0 0 8pt}}
h3{{font-size:12.5pt;margin:0 0 4pt}}
.rotulo{{font-size:8.5pt;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#3f4b66;margin:0 0 4pt}}
.uso{{margin:10pt 0 0;padding-left:14pt;font-size:10.2pt}}.uso li{{margin-bottom:3pt}}
.indice{{margin:4pt 0 0;border-top:1pt solid #cbd4e2}}
.indice div{{display:flex;justify-content:space-between;gap:10pt;padding:1.8pt 0;border-bottom:1pt dashed #cbd4e2;font-size:10.5pt}}
.tema-indice{{font-size:8.5pt;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#3f4b66;margin:4pt 0 0;padding:0 0 1pt;border-bottom:1pt dashed #cbd4e2}}
.indice .n{{color:#3f4b66;font-variant-numeric:tabular-nums}}
.indice .pag{{font-weight:700;font-variant-numeric:tabular-nums;min-width:28pt;text-align:right}}
.aviso{{border-left:5pt solid #ffb703;background:#f3f6fa;border-radius:0 12pt 12pt 0;padding:8pt 12pt;font-size:10pt;color:#3f4b66;margin-top:10pt}}
.aviso b{{color:#14213d}}
.tabla{{width:100%;border-collapse:collapse;margin:8pt 0 12pt;font-size:10.5pt}}
.tabla th,.tabla td{{border-bottom:1pt dashed #cbd4e2;padding:4pt 7pt;text-align:left;vertical-align:top}}
.tabla thead th{{font-size:8.5pt;letter-spacing:.08em;text-transform:uppercase;color:#3f4b66;border-bottom:1.5pt solid #14213d}}
.tabla td.c{{font-weight:800;font-size:13pt;font-variant-numeric:tabular-nums}}
.tabla td.c.nuevo{{color:#7a5200}}
.caja{{border:1pt solid #cbd4e2;border-radius:12pt;padding:8pt 12pt;margin:0 0 8pt;break-inside:avoid}}
.caja p{{margin:0 0 5pt}}.caja p:last-child{{margin:0}}
.lista{{margin:0 0 8pt;padding-left:14pt}}.lista li{{margin-bottom:3pt}}
.fuentes{{font-size:10pt;color:#3f4b66;margin:8pt 0 0;padding-left:0;line-height:1.35}}.fuentes li{{margin-bottom:2pt}}
.local{{border:1pt solid #cbd4e2;border-radius:10pt;padding:5pt 11pt 5pt;margin:0 0 5pt;break-inside:avoid;display:grid;grid-template-columns:44pt 1fr;gap:2pt 10pt}}
.local .num{{grid-row:span 3}}
.fed-tit{{font-size:10pt;margin:8pt 0 5pt}}
.feds{{display:grid;grid-template-columns:1fr 1fr;gap:0 6pt}}
.local.fed{{grid-template-columns:44pt 1fr}}
.local.fed .num{{grid-row:span 2}}
.local .q{{font-size:11pt;font-weight:650;line-height:1.25}}
.local .q-es{{font-size:9.5pt;color:#3f4b66;line-height:1.25}}
.local .donde{{font-size:10pt;color:#3f4b66;line-height:1.3}}
.local .linea{{grid-column:2;border-bottom:1.2pt solid #14213d;height:16pt;margin-top:0}}
.local .linea span{{font-size:8pt;color:#3f4b66}}
.ficha{{display:inline-block;background:#14213d;color:#f3f6fa;border-radius:6pt;padding:2.5pt 5pt;font-size:9.5pt;font-weight:650;letter-spacing:.06em;font-variant-numeric:tabular-nums;text-align:center;white-space:nowrap}}
.ficha em{{font-style:normal;color:#ffb703}}
.m65{{display:block;margin-top:4pt;font-size:8pt;font-weight:800;color:#7a5200;text-align:center;letter-spacing:.02em}}
.tema{{break-before:page}}
.cab-bloque{{border-top:5pt solid #ffb703;padding-top:8pt;margin:0 0 4pt;break-after:avoid}}
.cab-bloque .rotulo{{margin:0 0 2pt}}
.cab-bloque h2{{margin:0;font-size:16pt}}
.cab-bloque .en{{display:block;font-size:10.5pt;font-weight:600;color:#3f4b66;font-stretch:100%;margin-top:2pt}}
.cols{{display:grid;grid-template-columns:50pt 1fr 1fr;gap:0 14pt;font-size:8pt;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#3f4b66;padding:6pt 0 3pt;border-bottom:1.5pt solid #14213d;break-after:avoid}}
.preg{{display:grid;grid-template-columns:50pt 1fr 1fr;gap:0 14pt;padding:7pt 0 7pt;border-bottom:1pt dashed #9aa7bd;break-inside:avoid}}
.preg .en h3{{font-size:12pt;line-height:1.3;font-weight:650;margin:0 0 3pt}}
.preg .es h3{{font-size:11pt;line-height:1.3;font-weight:500;color:#14213d;margin:0 0 3pt}}
.preg ul{{margin:0;padding-left:11pt}}
.preg li{{margin:0 0 1pt}}
.preg .en li{{font-size:11.5pt;line-height:1.3}}
.preg .es li{{font-size:10.5pt;line-height:1.3;color:#3f4b66}}
.preg ul.larga{{columns:2;column-gap:12pt;padding-left:0}}
.preg ul.larga li{{margin-left:10pt}}
.arranque{{break-inside:avoid}}
.preg ul.larga li{{break-inside:avoid}}
.nota-of{{font-size:9pt;color:#3f4b66;margin:3pt 0 0}}
.app{{display:grid;grid-template-columns:1fr 132pt;gap:22pt;align-items:center;border:1pt solid #cbd4e2;border-radius:16pt;padding:20pt 22pt;margin-top:18pt}}
.app img{{width:44pt;height:44pt;border-radius:11pt;vertical-align:middle;margin-right:8pt}}
.app .nombre{{font-size:15pt;font-weight:800;vertical-align:middle}}
.app p{{font-size:11pt;color:#3f4b66;margin:10pt 0 0}}
.qr{{text-align:center;font-size:8.5pt;color:#3f4b66}}
.qr svg{{width:120pt;height:120pt;display:block;margin:0 auto 4pt}}
.legal{{font-size:10pt;color:#3f4b66;margin-top:18pt}}
.legal p{{margin:0 0 6pt}}
"""


ICONO_PDF: Path | None = None


def pdf_html(datos: dict, paginas: dict[str, int] | None) -> str:
    preguntas = datos["preguntas"]
    por_numero = {p["numero"]: p for p in preguntas}
    ast = asteriscos(preguntas)
    pag = (lambda k: str(paginas[k])) if paginas else (lambda k: "00")

    filas_indice, tema_visto = [], None
    for b in BLOQUES:
        if b[1] != tema_visto:
            tema_visto = b[1]
            filas_indice.append(f'<p class="tema-indice">{e(b[1])}</p>')
        filas_indice.append(
            f'<div><span>{b[3]}. {e(b[4])} <span class="n">· preguntas {b[6]}–{b[7]}</span></span><span class="pag">{pag(b[0])}</span></div>')
    indice = "".join(filas_indice)
    indice = (
        f'<div><span>El examen de 2025: lo que cambia</span><span class="pag">{pag("cambia")}</span></div>'
        f'<div><span>Las respuestas que dependen de dónde vive (para llenar)</span><span class="pag">{pag("locales")}</span></div>'
        + indice
    )

    portada = f"""
<section class="hoja portada">
  <div class="cab">
    <div class="perf"></div>
    <p class="marca">Juramento · Guía de estudio gratuita</p>
    <h1>Las 128 preguntas del examen de ciudadanía 2025</h1>
    <p class="sub">En inglés, como las publica USCIS, y en español al lado</p>
    <p class="sub-en" lang="en">128 Civics Questions and Answers (2025 version), with Spanish translation</p>
    <div class="perf b"></div>
  </div>
  <div class="cuadros">
    <div><b>128</b><span>preguntas para estudiar</span></div>
    <div><b>20</b><span>le puede hacer el oficial</span></div>
    <div><b>12</b><span>aciertos para aprobar</span></div>
    <div><b>*</b><span>las 20 de 65/20</span></div>
  </div>
  <ol class="uso">
    <li>La pregunta y las respuestas en <b>inglés</b> son el texto oficial de USCIS. En la entrevista se contesta normalmente en inglés, con las respuestas de esta lista (algunas preguntas piden dos, tres o cinco).</li>
    <li>La columna en <b>español</b> es para entenderlas. Es una traducción nuestra y no es oficial.</li>
    <li>Las preguntas con <b>*</b> son las 20 de la consideración especial 65/20: {", ".join(map(str, ast))}.</li>
    <li>Ocho respuestas cambian según dónde vive o con las elecciones y los nombramientos. En la página {pag("locales")} tiene dónde buscarlas y un espacio para anotarlas.</li>
  </ol>
  <p class="rotulo" style="margin-top:10pt">Contenido</p>
  <div class="indice">{indice}</div>
  <div class="aviso"><b>No es un documento del Gobierno de EE. UU. ni de USCIS.</b> Es una guía de estudio independiente y no es asesoría legal. Inglés: USCIS, <a href="{FUENTES[0][2]}">M-1778 (09/25)</a>. Revisado el {FECHA}.</div>
</section>"""

    cambia = f"""
<section class="hoja" id="cambia">
  <p class="rotulo">Antes de empezar</p>
  <h2>El examen de cívica de 2025: lo que cambia</h2>
  <p>Le toca el examen de 2025 si presentó el formulario N-400 <b>el 20 de octubre de 2025 o después</b>. Si lo presentó antes, le toca el examen de 2008, que tiene otras 100 preguntas: este PDF no sirve para ese.</p>
  <table class="tabla">
    <thead><tr><th scope="col"></th><th scope="col">Examen de 2008</th><th scope="col">Examen de 2025</th></tr></thead>
    <tbody>
      <tr><th scope="row">Preguntas para estudiar</th><td class="c">100</td><td class="c nuevo">128</td></tr>
      <tr><th scope="row">Cuántas le puede hacer el oficial</th><td class="c">10</td><td class="c nuevo">20</td></tr>
      <tr><th scope="row">Aciertos para aprobar</th><td class="c">6</td><td class="c nuevo">12</td></tr>
      <tr><th scope="row">Respuestas incorrectas con las que no aprueba</th><td class="c">5</td><td class="c nuevo">9</td></tr>
    </tbody>
  </table>
  <ul class="lista">
    <li><b>Es oral.</b> El oficial pregunta en inglés y usted contesta en voz alta. Deja de preguntar en cuanto llega a 12 respuestas correctas o a 9 incorrectas.</li>
    <li><b>Conteste con las respuestas de la lista.</b> USCIS sabe que puede haber otras correctas, pero recomienda usar las suyas, que son las de este PDF.</li>
    <li><b>Los cargos, con el nombre del día de la entrevista.</b> Si la pregunta es quién ocupa un cargo, se responde con quien lo ocupe ese día.</li>
    <li><b>El inglés, además de la cívica.</b> Durante la entrevista, el oficial comprueba que usted habla y entiende inglés. Además, tendrá que leer en voz alta bien 1 de 3 frases y escribir bien 1 de 3 frases.</li>
  </ul>
  <div class="caja">
    <h3>65/20: solo las 20 preguntas con asterisco (*)</h3>
    <p>Si al presentar el N-400 tiene 65 años o más y lleva 20 años o más como residente permanente, puede estudiar solo las 20 preguntas con asterisco: {", ".join(map(str, ast))}. El oficial le hace 10 y necesita 6 bien. Puede hacer el examen en el idioma que elija.</p>
  </div>
  <div class="caja">
    <h3>50/20 y 55/15: la cívica en su idioma</h3>
    <p>Si al presentar el N-400 tenía 50 años o más y 20 de residente permanente, o 55 años o más y 15 de residente, no hace el examen de inglés, pero sí el de cívica. Puede hacerlo en su idioma con un intérprete que usted lleva a la entrevista y que hable bien inglés y su idioma.</p>
    <p>Si no sabe cuál es su caso, consúltelo en <a href="https://www.uscis.gov/citizenship/exceptions-and-accommodations">uscis.gov</a> o pregunte a un abogado de inmigración o a un representante acreditado.</p>
  </div>
  <p class="fuentes">Fuentes, todas en uscis.gov: <a href="{FUENTES[1][2]}">«2025 Civics Test»</a> (actualizada el 17 de septiembre de 2025) y <a href="https://www.uscis.gov/citizenship/find-study-materials-and-resources/study-for-the-test">«Study for the Test»</a>; <a href="{FUENTES[2][2]}">«Exceptions and Accommodations»</a> (9 de enero de 2026); <a href="{FUENTES[3][2]}">«Check for Test Updates»</a> (18 de septiembre de 2025); y el <a href="{FUENTES[0][2]}">M-1778 (09/25)</a>.</p>
</section>"""

    filas = []
    for n, que, txt, url, nota in LOCALES:
        p = por_numero[n]
        filas.append(
            f'<div class="local"><div class="num"><span class="ficha">N.º&nbsp;<em>{n:03d}</em></span>'
            f'{"<span class=m65>* 65/20</span>" if p["asterisco"] else ""}</div>'
            f'<div><div class="q" lang="en">{e(p["pregunta"])}</div><div class="q-es">{e(p["preguntaEs"])}{(" " + e(que)) if n == 29 else ""}</div></div>'
            f'<div class="donde">Dónde buscarlo: <a href="{url}">{e(txt)}</a>. {e(nota)}</div>'
            f'<div class="linea"><span>Su respuesta:</span></div></div>'
        )
    fed = []
    for n, que in FEDERALES:
        p = por_numero[n]
        fed.append(
            f'<div class="local fed"><div class="num"><span class="ficha">N.º&nbsp;<em>{n:03d}</em></span>'
            f'{"<span class=m65>* 65/20</span>" if p["asterisco"] else ""}</div>'
            f'<div><div class="q" lang="en">{e(p["pregunta"])}</div><div class="q-es">{e(p["preguntaEs"])}</div></div>'
            f'<div class="linea"><span>Su respuesta:</span></div></div>'
        )
    filas.append(
        '<p class="fed-tit">Los cuatro cargos federales: búsquelos en '
        '<a href="https://www.uscis.gov/citizenship/testupdates">uscis.gov/citizenship/testupdates</a>, '
        'donde USCIS publica las respuestas al día.</p>'
        f'<div class="feds">{"".join(fed)}</div>'
    )
    locales = f"""
<section class="hoja" id="locales">
  <p class="rotulo">Para llenar</p>
  <h2>Las respuestas que dependen de dónde vive</h2>
  <p>Ocho respuestas cambian según su estado o con las elecciones y los nombramientos, así que no las ponemos. Búsquelas en el sitio web oficial <b>poco antes de su entrevista</b> y anótelas aquí: tras las elecciones de noviembre de 2026 pueden cambiar varias.</p>
  {"".join(filas)}
</section>"""

    bloques = []
    tema_anterior = None
    for bid, tema_es, tema_en, letra, tit_es, tit_en, desde, hasta in BLOQUES:
        filas = []
        for n in range(desde, hasta + 1):
            p = por_numero[n]
            m65 = '<span class="m65">* 65/20</span>' if p["asterisco"] else ""
            filas.append(
                f'<div class="preg"><div><span class="ficha">N.º&nbsp;<em>{n:03d}</em></span>{m65}</div>'
                f'<div class="en" lang="en"><h3>{e(p["pregunta"])}{AST if p["asterisco"] else ""}</h3>{lista_html(p["respuestas"])}{nota_html(p)}</div>'
                f'<div class="es"><h3>{e(p["preguntaEs"])}</h3>{lista_html(p["respuestasEs"])}{nota_html(p, False)}</div></div>'
            )
        nuevo_tema = tema_es != tema_anterior
        tema_anterior = tema_es
        bloques.append(
            f'<section id="{bid}">'
            f'<div class="arranque"><div class="cab-bloque"><p class="rotulo">{e(tema_es)} · <span lang="en">{e(tema_en)}</span></p>'
            f'<h2>{letra}. {e(tit_es)}<span class="en" lang="en">{letra}: {e(tit_en)}</span></h2></div>'
            f'<div class="cols"><span>N.º</span><span lang="en">English (oficial)</span><span>Español (no oficial)</span></div>'
            f'{filas[0]}</div>{"".join(filas[1:])}</section>'
        )

    icono = ICONO_PDF.as_uri() if ICONO_PDF else (RAIZ / "assets/apps/juramento.png").as_uri()
    final = f"""
<section class="tema" id="final">
  <p class="rotulo">Para seguir</p>
  <h2>Practicar en voz alta</h2>
  <p>En la entrevista no basta con saber la respuesta: hay que entender la pregunta en inglés y decirla en voz alta. Para eso hicimos Juramento.</p>
  <div class="app">
    <div>
      <img src="{icono}" alt="" /><span class="nombre">Juramento</span>
      <p>App para preparar en español la entrevista de ciudadanía: las 128 preguntas con audio, la Parte 9 del N-400, la lectura, el dictado y una práctica de la entrevista en la que el oficial pregunta con voz y usted contesta hablando. Sin cuentas y sin anuncios.</p>
      <p>Más información: <a href="{URL_BASE}">rafaelge96.github.io/apps/juramento</a></p>
    </div>
    <div class="qr">{qr_svg(URL_BASE)}Escanee para verla</div>
  </div>
  <div class="legal">
    <p><b>Sobre este documento.</b> Las preguntas y respuestas en inglés son el texto oficial de USCIS, «128 Civics Questions and Answers (2025 version)», M-1778 (09/25), sin cambios; es de dominio público. La traducción al español y el diseño son de RGE Studios y no son oficiales. Revisado el {FECHA}.</p>
    <p>No es un documento del Gobierno de EE. UU. ni de USCIS, ni está afiliado a ellos. No es asesoría legal: para su caso, hable con un abogado de inmigración o con un representante acreditado (<a href="https://www.uscis.gov/avoid-scams">uscis.gov/avoid-scams</a> explica cómo evitar fraudes).</p>
    <p>Puede imprimirlo y compartirlo gratis, sin cambiarlo. ¿Encontró un error? Escríbanos a <a href="mailto:rgescobar.studios@gmail.com">rgescobar.studios@gmail.com</a>. Versión en línea: <a href="{URL_PAGINA}">rafaelge96.github.io/apps/juramento/preguntas</a></p>
    <p>© 2026 Rafael González Escobar · RGE Studios</p>
  </div>
</section>"""

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8" />
<title>Las 128 preguntas del examen de ciudadanía 2025 en inglés y español</title>
<meta name="author" content="Rafael González Escobar" />
<style>{css_pdf()}</style></head>
<body>{portada}{cambia}{locales}{"".join(bloques)}{final}</body></html>"""


def imprimir(html_txt: str, salida: Path, tmp: Path) -> None:
    fuente = tmp / "pdf.html"
    fuente.write_text(html_txt, encoding="utf-8")
    perfil = tmp / "perfil"
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
         f"--user-data-dir={perfil}", "--no-pdf-header-footer", "--generate-pdf-document-outline",
         "--virtual-time-budget=4000", f"--print-to-pdf={salida}", fuente.as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180,
    )


def paginas_de(pdf: Path) -> dict[str, int]:
    from pypdf import PdfReader

    textos = [re.sub(r"\s+", " ", p.extract_text() or "") for p in PdfReader(str(pdf)).pages]
    def buscar(aguja: str, desde: int = 1) -> int:
        for i in range(desde, len(textos)):
            if aguja in textos[i]:
                return i + 1
        raise SystemExit(f"No encuentro «{aguja}» en el PDF")
    res = {"cambia": buscar("lo que cambia"), "locales": buscar("Las respuestas que dependen de dónde vive")}
    for b in BLOQUES:
        res[b[0]] = buscar(f"{b[3]}: {b[5]}", 2)
    return res


def metadatos(pdf: Path, final: Path) -> int:
    from pypdf import PdfReader, PdfWriter

    w = PdfWriter(clone_from=PdfReader(str(pdf)))
    w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    w.add_metadata({
        "/Title": "Las 128 preguntas del examen de ciudadanía 2025 en inglés y español",
        "/Author": "Rafael González Escobar (RGE Studios)",
        "/Subject": "Preguntas y respuestas oficiales de USCIS (M-1778, 09/25) con traducción no oficial al español",
        "/Keywords": "preguntas ciudadanía 2025, examen de ciudadanía en español, 128 preguntas, USCIS, civics test",
        "/Creator": "Juramento",
    })
    w._root_object[__import__("pypdf").generic.NameObject("/Lang")] = __import__("pypdf").generic.TextStringObject("es-US")
    with open(final, "wb") as f:
        w.write(f)
    return len(w.pages)


def imagen_og(salida: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    W, H = 1200, 630
    img = Image.new("RGB", (W, H), "#14213d")
    d = ImageDraw.Draw(img)
    for y in (34, H - 37):
        for x in range(48, W - 48, 24):
            d.rectangle([x, y, x + 12, y + 3], fill="#3f5076")

    def fuente(tam, peso, ancho=100):
        f = ImageFont.truetype(str(FUENTE), tam)
        try:
            ejes = {a["name"]: a for a in f.get_variation_axes()}
            valores = []
            for a in f.get_variation_axes():
                n = a["name"]
                valores.append(peso if n in ("Weight", b"Weight") else ancho if n in ("Width", b"Width") else a["default"])
            f.set_variation_by_axes(valores)
        except Exception:
            pass
        return f

    icono = Image.open(RAIZ / "assets/apps/juramento.png").convert("RGBA").resize((112, 112), Image.LANCZOS)
    masc = Image.new("L", (112, 112), 0)
    ImageDraw.Draw(masc).rounded_rectangle([0, 0, 111, 111], 26, fill=255)
    img.paste(icono, (72, 88), masc)
    d.text((206, 104), "JURAMENTO · GUÍA GRATUITA", font=fuente(26, 700, 112), fill="#b9c4d8")
    d.text((206, 140), "No es una web del Gobierno ni de USCIS", font=fuente(24, 500), fill="#b9c4d8")
    d.text((72, 236), "Las 128 preguntas del examen", font=fuente(64, 800, 118), fill="#f3f6fa")
    d.text((72, 312), "de ciudadanía 2025", font=fuente(64, 800, 118), fill="#f3f6fa")
    d.rounded_rectangle([72, 404, 136, 410], 3, fill="#ffb703")
    d.text((72, 432), "En inglés y en español, con las respuestas oficiales", font=fuente(32, 500), fill="#dfe6f1")
    f_pill = fuente(30, 800)
    texto = "PDF gratis para imprimir"
    ancho = d.textlength(texto, font=f_pill)
    d.rounded_rectangle([72, 494, 72 + ancho + 64, 560], 33, fill="#ffb703")
    d.text((104, 527), texto, font=f_pill, fill="#14213d", anchor="lm")
    img.save(salida, "JPEG", quality=86, optimize=True, progressive=True)


def muestra(pdf: Path, salida: Path, pagina: int) -> None:
    """Imagen de una página del PDF para la cabecera (PDFKit de macOS)."""
    from PIL import Image

    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["swift", str(RAIZ / "scripts/render_pdf_pagina.swift"), str(pdf), t, "1.0"],
                       check=True, stdout=subprocess.DEVNULL, timeout=300)
        img = Image.open(Path(t) / f"p{pagina:02d}.png").convert("RGB")
        img.resize((660, round(660 * img.height / img.width)), Image.LANCZOS).save(
            salida, "JPEG", quality=80, optimize=True, progressive=True)


def main() -> None:
    datos = cargar()
    if not Path(CHROME).exists():
        raise SystemExit("Falta Google Chrome")
    pdf_final = DESTINO / PDF_NOMBRE
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        global ICONO_PDF
        from PIL import Image
        ICONO_PDF = tmp / "icono.png"
        Image.open(RAIZ / "assets/apps/juramento.png").convert("RGBA").resize((176, 176), Image.LANCZOS).save(ICONO_PDF, optimize=True)
        crudo = tmp / "1.pdf"
        imprimir(pdf_html(datos, None), crudo, tmp)
        paginas = paginas_de(crudo)
        crudo2 = tmp / "2.pdf"
        imprimir(pdf_html(datos, paginas), crudo2, tmp)
        assert paginas_de(crudo2) == paginas, "El índice movió las páginas"
        total = metadatos(crudo2, pdf_final)
        if "--html-pdf" in sys.argv:
            shutil.copy(tmp / "pdf.html", RAIZ / "scripts/.pdf-preguntas.html")
    peso = pdf_final.stat().st_size
    peso_txt = f"{peso / 1024:.0f} KB" if peso < 1024 * 1024 else f"{peso / 1048576:.1f} MB".replace(".", ",")
    (DESTINO / "preguntas").mkdir(exist_ok=True)
    (DESTINO / "preguntas/index.html").write_text(pagina_web(datos, peso_txt, total), encoding="utf-8")
    imagen_og(DESTINO / "img/og-preguntas.jpg")
    muestra(pdf_final, DESTINO / "img/pdf-muestra.jpg", paginas["principios"])
    print(f"PDF: {pdf_final.relative_to(RAIZ)} ({total} páginas, {peso_txt}); índice {paginas}")
    print(f"Página: apps/juramento/preguntas/index.html; imagen: apps/juramento/img/og-preguntas.jpg")


if __name__ == "__main__":
    main()
