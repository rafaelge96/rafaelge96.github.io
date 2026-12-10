#!/usr/bin/env python3
"""Genera las páginas de Mérito por oposición.

Salida (en este repo):
  apps/merito/<slug>/index.html   una página por oposición (20)
  apps/merito/oposiciones/index.html   el índice
  apps/merito/merito.css               el estilo común
  sitemap.xml                          portada + Mérito + índice + 20 páginas

Los datos salen del repo de la app (OpoIA), sin escribir nada en él:
  - sharedLogic/.../config/CatalogoGenerado.kt  catálogo de las 20 (nombre,
    organismo, temario, formato del examen y fuentes de las que llegan por
    descarga);
  - sharedLogic/.../config/*.kt                 temario de las que van en código;
  - contenido/packs/<id>__*.json                preguntas y exámenes oficiales;
  - sharedLogic/.../data/TestsSeed*.kt          preguntas de la Constitución.

Uso: python3 scripts/gen_merito_oposiciones.py [ruta-a-OpoIA]
"""
import glob
import html
import json
import os
import random
import re
import sys
from collections import OrderedDict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPOIA = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/AndroidStudioProjects/Apps/OpoIA")
KT = os.path.join(OPOIA, "sharedLogic/src/commonMain/kotlin/com/rafaelge/opoia")
PACKS = os.path.join(OPOIA, "contenido/packs")

SITIO = "https://rafaelge96.github.io"
BASE = SITIO + "/apps/merito"
ANIO = 2026
FECHA = "2026-12-10"
VCSS = 1
PLAY = "https://play.google.com/store/apps/details?id=com.rafaelge.laconstitucion"
APPSTORE = "https://apps.apple.com/es/app/id6787350425"
CORREO = "rgescobar.studios@gmail.com"
TOTAL = 20

# id del catálogo -> (slug de la URL, nombre para el título)
SLUGS = OrderedDict([
    ("constitucion", ("constitucion", "de la Constitución Española")),
    ("auxadministrativo", ("auxiliar-administrativo-estado", "Auxiliar Administrativo del Estado")),
    ("administrativoestado", ("administrativo-estado", "Administrativo del Estado")),
    ("gestionestado", ("gestion-estado", "Gestión del Estado")),
    ("tai", ("tecnicos-auxiliares-informatica", "Técnicos Auxiliares de Informática (TAI)")),
    ("gestionprocesal", ("gestion-procesal", "Gestión Procesal")),
    ("tramitacion", ("tramitacion-procesal", "Tramitación Procesal")),
    ("auxiliojudicial", ("auxilio-judicial", "Auxilio Judicial")),
    ("administrativoss", ("administrativo-seguridad-social", "Administrativo de la Seguridad Social")),
    ("agenteshacienda", ("agentes-hacienda", "Agentes de Hacienda")),
    ("guardiacivil", ("guardia-civil", "Guardia Civil")),
    ("policia", ("policia-nacional", "Policía Nacional")),
    ("prisiones", ("prisiones", "Prisiones (Ayudantes de IIPP)")),
    ("celadorsas", ("celador-sas", "Celador del SAS")),
    ("tcae", ("tcae-sas", "TCAE del SAS")),
    ("auxiliarsas", ("auxiliar-administrativo-sas", "Auxiliar Administrativo del SAS")),
    ("juntaandalucia", ("auxiliar-administrativo-junta-andalucia", "Auxiliar Administrativo de la Junta de Andalucía")),
    ("juntaandaluciac1", ("administrativo-junta-andalucia", "Administrativo de la Junta de Andalucía")),
    ("auxiliarmadrid", ("auxiliar-comunidad-madrid", "Auxiliar Administrativo de la Comunidad de Madrid")),
    ("auxiliaraytomadrid", ("auxiliar-ayuntamiento-madrid", "Auxiliar Administrativo del Ayuntamiento de Madrid")),
])

# Sin exámenes oficiales en la app: el título dice «temario y simulacros».
SIN_EXAMENES = {"constitucion", "guardiacivil"}

# Fuentes de las oposiciones que van en código (las mismas que la ficha de las tiendas).
BOE = "https://www.boe.es"
F_INAP = {"titulo": "Convocatorias, programas, exámenes y plantillas",
          "detalle": "Publicados en el BOE y por el Instituto Nacional de Administración Pública (INAP).",
          "url": "https://www.inap.es"}
F_NORMAS = {"titulo": "Normativa", "detalle": "Textos consolidados del Boletín Oficial del Estado.", "url": BOE}
F_JUSTICIA = [
    {"titulo": "Convocatoria y programa",
     "detalle": "Orden PJC/1549/2025, de 22 de diciembre (BOE-A-2025-27053).",
     "url": "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2025-27053"},
    {"titulo": "Exámenes y plantillas",
     "detalle": "Cuadernillos y plantillas del Tribunal Calificador Único, publicados por el Ministerio de la Presidencia, Justicia y Relaciones con las Cortes.",
     "url": "https://www.mjusticia.gob.es/es/ciudadania/empleo-publico"},
    F_NORMAS,
]
FUENTES_CODIGO = {
    "constitucion": [{"titulo": "Constitución Española de 1978",
                      "detalle": "Texto consolidado del Boletín Oficial del Estado (BOE-A-1978-31229).",
                      "url": "https://www.boe.es/buscar/act.php?id=BOE-A-1978-31229"}],
    "auxadministrativo": [F_INAP, F_NORMAS],
    "administrativoestado": [F_INAP, F_NORMAS],
    "tramitacion": F_JUSTICIA,
    "auxiliojudicial": F_JUSTICIA,
    "guardiacivil": [
        {"titulo": "Temario oficial",
         "detalle": "Anexo I de la Resolución de 26 de junio de 2019 de la Dirección General de la Guardia Civil, modificada por la de 3 de octubre de 2022.",
         "url": "https://web.guardiacivil.es/documentos/tablon_de_anuncios/Temario_Guardias_actualizado.pdf"},
        {"titulo": "Convocatorias", "detalle": "Dirección General de la Guardia Civil.", "url": "https://www.guardiacivil.es"},
        F_NORMAS,
    ],
    "prisiones": [
        {"titulo": "Convocatoria y programa",
         "detalle": "Resolución de 14 de junio de 2026, de la Subsecretaría del Interior (BOE-A-2026-13226). Programa: anexo I.",
         "url": "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-13226"},
        {"titulo": "Exámenes y plantillas", "detalle": "Ministerio del Interior.", "url": "https://www.interior.gob.es"},
        F_NORMAS,
    ],
}

# Exámenes oficiales que van en código (ExamenesAux2025.kt y ExamenesAdmin2026.kt).
EXAMENES_CODIGO = {
    "auxadministrativo": [(2025, "Convocatoria 2025 · Ingreso libre · Modelo A"),
                          (2025, "Convocatoria 2025 · Ingreso libre · Modelo B"),
                          (2025, "Convocatoria 2025 · Promoción interna · Modelo A"),
                          (2025, "Convocatoria 2025 · Promoción interna · Modelo B")],
    "administrativoestado": [(2026, "Ingreso libre · Modelo A"), (2026, "Ingreso libre · Modelo B"),
                             (2026, "Promoción interna · Modelo A"), (2026, "Promoción interna · Modelo B")],
}

# Formato del examen de las que van en código (de su configuración y sus exámenes).
FORMATO_CODIGO = {
    "auxadministrativo": "Ejercicio único de 110 preguntas en 90 minutos: 30 del bloque I y 30 psicotécnicas en la primera parte, y 50 del bloque II en la segunda.",
    "administrativoestado": "Primera parte de 70 preguntas y segunda parte con dos supuestos prácticos de 20 preguntas (ingreso libre).",
}

TEMARIO_CODIGO = {
    "auxadministrativo": ("config/AppConfig.kt", (364, 455)),
    "administrativoestado": ("config/AppConfig.kt", (512, 596)),
    "prisiones": ("config/TemarioPrisiones.kt", None),
    "tramitacion": ("config/TemarioTramitacion.kt", None),
    "auxiliojudicial": ("config/TemarioAuxilioJudicial.kt", None),
    "guardiacivil": ("config/AppConfigGuardiaCivil.kt", None),
}

CADENA = r'"((?:[^"\\]|\\.)*)"'
ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def kt_texto(s):
    return json.loads('"' + s.replace("\\$", "$") + '"')


def leer_catalogo():
    src = open(os.path.join(KT, "config/CatalogoGenerado.kt"), encoding="utf-8").read()
    cuerpo = src.split("listOf(", 1)[1].rsplit(").joinToString", 1)[0]
    trozos = re.findall(r'^\s*' + CADENA + r',?\s*$', cuerpo, re.M)
    return json.loads("".join(kt_texto(t) for t in trozos))


def temario_codigo(oid):
    ruta, rango = TEMARIO_CODIGO[oid]
    texto = open(os.path.join(KT, ruta), encoding="utf-8").read()
    if rango:
        texto = "\n".join(texto.split("\n")[rango[0] - 1:rango[1]])
    temas = [{"bloque": int(b), "numero": int(n), "nombre": kt_texto(s)}
             for b, n, s in re.findall(r'TemaOficial\(\s*(\d+),\s*(\d+),\s*' + CADENA, texto)]
    return temas


def preguntas_constitucion():
    texto = "".join(open(os.path.join(KT, "data", f), encoding="utf-8").read()
                    for f in ("TestsSeed.kt", "TestsSeedAmpliacion.kt"))
    patron = r't\(\s*' + r',\s*'.join([CADENA] * 8) + r',\s*(\d)\s*,\s*' + CADENA + r',\s*' + CADENA
    salida = []
    for m in re.findall(patron, texto):
        salida.append({"id": m[0], "pack": m[1], "enunciado": kt_texto(m[3]),
                       "opciones": [kt_texto(x) for x in m[4:8]], "correcta": int(m[8]),
                       "explicacion": kt_texto(m[9]), "fuente": kt_texto(m[10])})
    return salida


def leer_packs(oid, reutilizados):
    ids, preguntas, examenes = set(), [], []
    propios = sorted(glob.glob(os.path.join(PACKS, oid + "__*.json")))
    ajenos = [os.path.join(PACKS, r) for r in reutilizados if os.path.exists(os.path.join(PACKS, r))]
    for ruta in propios + ajenos:
        d = json.load(open(ruta, encoding="utf-8"))
        nombre = os.path.basename(ruta)
        for q in d.get("preguntas", []):
            if q["id"] in ids:
                continue
            ids.add(q["id"])
            if ruta in propios:
                preguntas.append(dict(q, pack=nombre))
        if ruta in propios:
            examenes.extend(d.get("examenes") or [])
    vistos, sesiones = set(), []
    for e in examenes:
        if e["titulo"] in vistos:
            continue
        vistos.add(e["titulo"])
        sesiones.append((e["anio"], e["titulo"]))
    sesiones.sort(key=lambda x: (-x[0], x[1]))
    return len(ids), preguntas, sesiones


def apta(q):
    ops = q["opciones"]
    texto = q["enunciado"] + "".join(ops) + q["explicacion"]
    return (30 <= len(q["enunciado"]) <= 230
            and 60 <= len(q["explicacion"]) <= 420
            and all(0 < len(o) <= 140 for o in ops)
            and len(set(ops)) == len(ops) >= 3
            and 0 <= q["correcta"] < len(ops)
            and "\n" not in texto and "|" not in texto
            and bool(q.get("fuente")))


def ejemplos(oid, preguntas, n=4):
    aptas = [q for q in preguntas if apta(q)]
    propias = [q for q in aptas if not q["id"].startswith("gen_") and q.get("seccion") != "Examen oficial"
               and "examenes" not in q["pack"]]
    grupo = propias if len(propias) >= 40 else aptas
    rnd = random.Random("merito-" + oid)
    rnd.shuffle(grupo)
    elegidas, packs = [], set()
    for q in grupo:
        if q["pack"] in packs:
            continue
        elegidas.append(q)
        packs.add(q["pack"])
        if len(elegidas) == n:
            break
    for q in grupo:  # pocos packs: se completa con otras del mismo grupo
        if len(elegidas) == n:
            break
        if q not in elegidas:
            elegidas.append(q)
    return elegidas


def miles(n):
    return f"{n:,}".replace(",", ".")


def mas_de(n):
    paso = 100 if n < 10000 else 1000
    return miles(n // paso * paso)


def lista_anios(anios):
    a = sorted(set(anios))
    if len(a) > 3:
        return f"de {a[0]} a {a[-1]}"
    if len(a) == 1:
        return str(a[0])
    return ", ".join(str(x) for x in a[:-1]) + " y " + str(a[-1])


def e(s):
    return html.escape(s, quote=True)


def formato(cfg_examen):
    bloques = cfg_examen.get("bloques") or []
    if not bloques:
        return ""
    total = sum(b["preguntas"] for b in bloques)
    partes = "; ".join(f"{b['nombre'].lower()}: {b['preguntas']}" for b in bloques)
    return f"{total} preguntas en {cfg_examen.get('minutos', 90)} minutos ({partes})."


def preparar():
    cat = leer_catalogo()
    organismos = {o["id"]: o for o in cat["organismos"]}
    datos = []
    for o in cat["oposiciones"]:
        oid = o["id"]
        if oid not in SLUGS:
            raise SystemExit(f"Oposición sin slug: {oid}")
        cfg = o.get("config") or {}
        slug, titulo_nombre = SLUGS[oid]
        if oid == "constitucion":
            preg = preguntas_constitucion()
            total, sesiones = len(preg), []
            temas = []
        else:
            total, preg, sesiones = leer_packs(oid, cfg.get("packsReutilizados", []))
            temas = cfg.get("temario") or temario_codigo(oid)
        sesiones = sesiones or EXAMENES_CODIGO.get(oid, [])
        if oid in SIN_EXAMENES:
            sesiones = []
        datos.append({
            "id": oid, "slug": slug, "nombre": o["nombre"], "titulo_nombre": titulo_nombre,
            "subtitulo": o.get("subtitulo", ""), "etiqueta": o.get("etiqueta", ""),
            "completo": cfg.get("nombreCompleto") or o.get("etiqueta", ""),
            "organismo": organismos[o["organismo"]], "orden": o["orden"],
            "temas": temas, "bloques": cfg.get("bloquesOficiales") or [],
            "total": total, "sesiones": sesiones,
            "formato": formato(cfg.get("examen", {})) if cfg else FORMATO_CODIGO.get(oid, ""),
            "fuentes": cfg.get("fuentes") or FUENTES_CODIGO[oid],
            "ejemplos": ejemplos(oid, preg),
        })
    if len(datos) != TOTAL:
        raise SystemExit(f"Se esperaban {TOTAL} oposiciones y hay {len(datos)}")
    for d in datos:
        if len(d["ejemplos"]) < 3:
            raise SystemExit(f"{d['id']}: solo {len(d['ejemplos'])} preguntas de ejemplo")
        if d["id"] != "constitucion" and not d["temas"]:
            raise SystemExit(f"{d['id']}: sin temario")
    return datos, organismos


def titulo_de(d):
    cola = "temario y simulacros" if d["id"] in SIN_EXAMENES else "temario y exámenes oficiales"
    return f"Test {d['titulo_nombre']} {ANIO}: {cola}"


def descripcion_de(d):
    if d["id"] == "constitucion":
        return (f"Test de la Constitución Española {ANIO}: el texto por títulos, más de {mas_de(d['total'])} "
                "preguntas explicadas con su artículo y simulacros. Materia común de todas las oposiciones.")
    partes = [f"{len(d['temas'])} temas", f"más de {mas_de(d['total'])} preguntas explicadas"]
    if d["sesiones"]:
        partes.append(f"{len(d['sesiones'])} exámenes oficiales ({lista_anios(a for a, _ in d['sesiones'])})")
    else:
        partes.append("simulacros con el formato del examen")
    texto = f"Test {d['titulo_nombre']} {ANIO}: " + ", ".join(partes[:-1]) + " y " + partes[-1] + "."
    return texto if len(texto) > 135 else texto + " En Android e iPhone."


def faq_de(d):
    n = d["titulo_nombre"]
    if d["id"] == "constitucion":
        incluye = (f"El texto de la Constitución organizado por títulos, con lectura guiada, más de {mas_de(d['total'])} "
                   "preguntas con su explicación y el artículo del que salen, y simulacros cronometrados.")
    else:
        incluye = f"Los {len(d['temas'])} temas del programa oficial, más de {mas_de(d['total'])} preguntas con su explicación y su fuente"
        if d["sesiones"]:
            incluye += (f", {len(d['sesiones'])} exámenes oficiales de {lista_anios(a for a, _ in d['sesiones'])} "
                        "corregidos con la plantilla del tribunal")
        incluye += " y simulacros con el formato del examen."
    return [
        (f"¿Mérito es una app oficial de {n}?",
         "No. Mérito es una aplicación de estudio independiente: no es oficial ni está vinculada a ningún ministerio, "
         "organismo público ni tribunal. Su contenido se basa en fuentes públicas que se citan en cada pregunta. "
         "Consulta siempre la convocatoria publicada en el boletín oficial."),
        (f"¿Qué incluye Mérito para {n}?", incluye),
        ("¿Funciona sin conexión?",
         "Sí. Cuando la app descarga el temario de tu oposición, puedes leer, hacer tests y simulacros sin internet."),
        ("¿Cuánto cuesta?",
         "Mérito funciona con una suscripción mensual, anual o anual en 12 cuotas. El anual empieza con 7 días gratis "
         "la primera vez que te suscribes. Se gestiona y se cancela desde la tienda donde te suscribiste."),
        ("¿Puedo preparar más de una oposición?",
         f"Sí. La misma suscripción vale para las {TOTAL} oposiciones de la app y puedes cambiar o preparar dos a la vez, "
         "cada una con su progreso."),
    ]


def cabeza(titulo, descripcion, canonica, css, raiz, jsonld):
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}" />
<link rel="canonical" href="{canonica}" />
<meta property="og:type" content="website" />
<meta property="og:title" content="{e(titulo)}" />
<meta property="og:description" content="{e(descripcion)}" />
<meta property="og:url" content="{canonica}" />
<meta property="og:image" content="{SITIO}/assets/apps/merito/01-oposiciones.jpg" />
<meta property="og:locale" content="es_ES" />
<link rel="icon" type="image/png" href="{raiz}assets/apps/merito.png" />
<link rel="apple-touch-icon" href="{raiz}assets/apps/merito.png" />
<link rel="stylesheet" href="{css}?v={VCSS}" />
<script type="application/ld+json">
{json.dumps(jsonld, ensure_ascii=False, indent=1)}
</script>
</head>
<body class="merito">
"""


def tiendas(raiz):
    return f"""<div class="tiendas">
        <a href="{PLAY}"><img src="{raiz}assets/badges/google-play.png" alt="Disponible en Google Play" width="182" height="54" /></a>
        <a href="{APPSTORE}"><img src="{raiz}assets/badges/app-store.svg" alt="Descárgalo en el App Store" width="162" height="54" /></a>
      </div>"""


def pie():
    return f"""<footer>
  <div>
    <span>© Rafael González Escobar</span>
    <a href="../">Mérito</a>
    <a href="../oposiciones/">Todas las oposiciones</a>
    <a href="../privacidad.html">Política de privacidad</a>
    <a href="../terminos.html">Condiciones de uso</a>
    <a href="mailto:{CORREO}">Contacto</a>
  </div>
</footer>
</body>
</html>
"""


AVISO = ("<p class=\"oficial\"><strong>Importante:</strong> Mérito no es una aplicación oficial ni está vinculada a ningún "
         "ministerio, organismo público ni órgano de selección. Los contenidos se basan en fuentes públicas, como el BOE, "
         "los boletines autonómicos y las convocatorias y exámenes oficiales, que se citan en la propia app. La convocatoria "
         "publicada en el boletín oficial es la única que manda.</p>")


def app_jsonld(url):
    return {"@type": "SoftwareApplication", "name": "Mérito", "url": url,
            "applicationCategory": "EducationalApplication", "operatingSystem": "Android, iOS",
            "inLanguage": "es-ES", "author": {"@type": "Person", "name": "Rafael González Escobar"},
            "downloadUrl": [PLAY, APPSTORE]}


def agrupar(datos, organismos):
    grupos = OrderedDict()
    for org in sorted(organismos.values(), key=lambda x: x["orden"]):
        miembros = sorted([d for d in datos if d["organismo"]["id"] == org["id"]], key=lambda x: x["orden"])
        if miembros:
            grupos[org["id"]] = (org, miembros)
    return grupos


def nombre_grupo(org):
    return "Materia común" if org["id"] == "todas" else org["corto"]


def pagina(d, datos, organismos):
    url = f"{BASE}/{d['slug']}/"
    titulo = titulo_de(d)
    desc = descripcion_de(d)
    faq = faq_de(d)
    jsonld = {"@context": "https://schema.org", "@graph": [
        dict(app_jsonld(url), description=desc),
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": p, "acceptedAnswer": {"@type": "Answer", "text": r}} for p, r in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Mérito", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Oposiciones", "item": BASE + "/oposiciones/"},
            {"@type": "ListItem", "position": 3, "name": d["nombre"], "item": url}]},
    ]}
    raiz = "../../../"
    out = [cabeza(titulo, desc, url, "../merito.css", raiz, jsonld)]
    convoca = d["organismo"].get("convoca")
    lema = e(d["completo"]) + (f". Convoca: {e(convoca)}." if convoca else ".")
    if d["id"] == "constitucion":
        lema = "La Constitución Española de 1978, la materia común que entra en todas las oposiciones."
    out.append(f"""<header class="cabecera">
  <div class="portada">
    <nav class="migas" aria-label="Ruta"><a href="../">Mérito</a> › <a href="../oposiciones/">Oposiciones</a> › <span>{e(d['nombre'])}</span></nav>
    <div class="marca"><img src="{raiz}assets/apps/merito.png" alt="Icono de Mérito" width="72" height="72" /><span>Mérito</span></div>
    <h1>{e(titulo)}</h1>
    <div class="filete"></div>
    <p class="lema">{lema}</p>
    {tiendas(raiz)}
    <p class="nota">App de estudio independiente para Android, iPhone y iPad. No es oficial ni está vinculada a ningún organismo público.</p>
  </div>
</header>
<main>
""")
    # Cifras
    cifras = []
    if d["temas"]:
        cifras.append((str(len(d["temas"])), "temas del programa oficial"))
    elif d["id"] == "constitucion":
        cifras.append(("12", "partes: preámbulo, título preliminar y títulos I a X"))
    cifras.append((f"+{mas_de(d['total'])}", "preguntas con su explicación y su fuente"))
    if d["sesiones"]:
        cifras.append((str(len(d["sesiones"])), f"exámenes oficiales ({lista_anios(a for a, _ in d['sesiones'])})"))
    else:
        cifras.append(("Simulacros", "cronometrados, con el formato del examen"))
    out.append('<section class="bloque">\n  <h2>Qué incluye</h2>\n  <div class="cifras">\n')
    for num, txt in cifras:
        out.append(f'    <div class="cifra"><b>{e(num)}</b><span>{e(txt)}</span></div>\n')
    out.append("  </div>\n")
    if d["formato"]:
        out.append(f'  <p class="formato"><strong>Simulacro como el examen:</strong> {e(d["formato"])}</p>\n')
    out.append("""  <div class="ventajas">
    <div class="ventaja"><b>Todo el temario, ordenado</b><p>Por bloques y temas, con el texto consolidado de las fuentes oficiales y lectura guiada en voz alta.</p></div>
    <div class="ventaja"><b>Cada respuesta, explicada</b><p>Con su explicación y la norma o el documento oficial de donde sale.</p></div>
    <div class="ventaja"><b>Tu nota, al momento</b><p>Test por tema y por dificultad, repaso de fallos y estadísticas de por dónde vas.</p></div>
  </div>
</section>
""")
    # Exámenes
    if d["sesiones"]:
        out.append(f'<section class="bloque gris">\n  <h2>Exámenes oficiales de {e(d["titulo_nombre"])}</h2>\n'
                   '  <p>Cada uno completo, como el día del examen, y sus preguntas también repartidas por tema. '
                   'Las respuestas siguen la plantilla publicada por el tribunal.</p>\n  <ul class="examenes">\n')
        for anio, t in d["sesiones"]:
            out.append(f"    <li><span class=\"anio\">{anio}</span> {e(t)}</li>\n")
        out.append("  </ul>\n</section>\n")
    # Temario
    if d["temas"]:
        out.append(f'<section class="bloque">\n  <h2>Temario de {e(d["titulo_nombre"])}</h2>\n'
                   f'  <details class="temario">\n    <summary>Ver los {len(d["temas"])} temas del programa</summary>\n')
        actual = None
        for t in d["temas"]:
            if t["bloque"] != actual:
                if actual is not None:
                    out.append("    </ol>\n")
                actual = t["bloque"]
                nb = d["bloques"][actual - 1] if 0 < actual <= len(d["bloques"]) else ""
                if len({x["bloque"] for x in d["temas"]}) > 1:
                    rom = ROMANOS[actual - 1] if 0 < actual <= len(ROMANOS) else str(actual)
                    out.append(f"    <h3>Bloque {rom}{(' · ' + e(nb)) if nb else ''}</h3>\n")
                out.append(f'    <ol start="{t["numero"]}">\n')
            out.append(f"      <li>{e(t['nombre'])}</li>\n")
        out.append("    </ol>\n  </details>\n</section>\n")
    # Ejemplos
    out.append('<section class="bloque gris">\n'
               f'  <h2>Preguntas de ejemplo</h2>\n  <p>Así son las preguntas de la app, con la respuesta correcta y su explicación.</p>\n')
    letras = "abcd"
    for i, q in enumerate(d["ejemplos"], 1):
        out.append(f'  <article class="pregunta">\n    <p class="enunciado"><span>{i}.</span> {e(q["enunciado"])}</p>\n    <ol class="opciones">\n')
        for j, op in enumerate(q["opciones"]):
            cls = ' class="ok"' if j == q["correcta"] else ""
            out.append(f'      <li{cls}><b>{letras[j]})</b> {e(op)}</li>\n')
        out.append(f'    </ol>\n    <details>\n      <summary>Ver la explicación</summary>\n'
                   f'      <p>{e(q["explicacion"])}</p>\n      <p class="fuente">Fuente: {e(q["fuente"])}</p>\n'
                   "    </details>\n  </article>\n")
    out.append("</section>\n")
    # Fuentes
    out.append('<section class="bloque">\n  <h2>Fuentes oficiales</h2>\n  <ul class="fuentes">\n')
    for f in d["fuentes"]:
        enlace = f' <a href="{e(f["url"])}">{e(f["url"])}</a>' if f.get("url") else ""
        out.append(f"    <li><b>{e(f['titulo'])}.</b> {e(f.get('detalle', ''))}{enlace}</li>\n")
    out.append("  </ul>\n</section>\n")
    # Preguntas frecuentes
    out.append('<section class="bloque gris">\n  <h2>Preguntas frecuentes</h2>\n')
    for p, r in faq:
        out.append(f'  <details class="faq">\n    <summary>{e(p)}</summary>\n    <p>{e(r)}</p>\n  </details>\n')
    out.append("</section>\n")
    # Otras oposiciones
    out.append(f'<section class="bloque">\n  <h2>Las otras oposiciones de Mérito</h2>\n'
               f'  <p>Una sola suscripción para las {TOTAL}. <a href="../oposiciones/">Ver todas</a>.</p>\n  <div class="grupos">\n')
    for org, miembros in agrupar(datos, organismos).values():
        otros = [m for m in miembros if m["id"] != d["id"]]
        if not otros:
            continue
        out.append(f'    <div class="grupo"><h3>{e(nombre_grupo(org))}</h3><ul>\n')
        for m in otros:
            out.append(f'      <li><a href="../{m["slug"]}/">{e(m["nombre"])}</a></li>\n')
        out.append("    </ul></div>\n")
    out.append(f"  </div>\n  {AVISO}\n</section>\n</main>\n")
    out.append(pie())
    return "".join(out)


def indice(datos, organismos):
    url = BASE + "/oposiciones/"
    titulo = f"Test de oposiciones {ANIO}: las {TOTAL} oposiciones de Mérito"
    desc = (f"Las {TOTAL} oposiciones de Mérito: Estado, Justicia, Interior, Hacienda, Seguridad Social, SAS, "
            "Junta de Andalucía y Madrid. Temario, tests y exámenes oficiales.")
    jsonld = {"@context": "https://schema.org", "@graph": [
        dict(app_jsonld(url), description=desc),
        {"@type": "ItemList", "name": titulo, "numberOfItems": len(datos), "itemListElement": [
            {"@type": "ListItem", "position": i, "name": d["nombre"], "url": f"{BASE}/{d['slug']}/"}
            for i, d in enumerate(sorted(datos, key=lambda x: x["orden"]), 1)]},
    ]}
    raiz = "../../../"
    out = [cabeza(titulo, desc, url, "../merito.css", raiz, jsonld)]
    out.append(f"""<header class="cabecera">
  <div class="portada">
    <nav class="migas" aria-label="Ruta"><a href="../">Mérito</a> › <span>Oposiciones</span></nav>
    <div class="marca"><img src="{raiz}assets/apps/merito.png" alt="Icono de Mérito" width="72" height="72" /><span>Mérito</span></div>
    <h1>{e(titulo)}</h1>
    <div class="filete"></div>
    <p class="lema">Elige la tuya: temario, tests con cada respuesta explicada, simulacros como el examen real y exámenes oficiales con su plantilla.</p>
    {tiendas(raiz)}
    <p class="nota">Una sola suscripción para todas. App de estudio independiente: no es oficial ni está vinculada a ningún organismo público.</p>
  </div>
</header>
<main>
<section class="bloque">
""")
    for org, miembros in agrupar(datos, organismos).values():
        out.append(f'  <h2 class="org">{e(nombre_grupo(org))}</h2>\n  <div class="tarjetas">\n')
        for m in miembros:
            datos_m = []
            if m["temas"]:
                datos_m.append(f"{len(m['temas'])} temas")
            datos_m.append(f"+{mas_de(m['total'])} preguntas")
            if m["sesiones"]:
                datos_m.append(f"{len(m['sesiones'])} exámenes oficiales")
            out.append(f'    <a class="tarjeta" href="../{m["slug"]}/"><b>{e(m["nombre"])}</b>'
                       f'<span class="sub">{e(m["subtitulo"])}</span><span class="datos">{e(" · ".join(datos_m))}</span></a>\n')
        out.append("  </div>\n")
    out.append(f"  {AVISO}\n</section>\n</main>\n")
    out.append(pie())
    return "".join(out)


CSS = """/* Mérito · páginas por oposición. Generado por scripts/gen_merito_oposiciones.py */
:root { --verde:#0e6b55; --verde2:#0a4f40; --menta:#e3f2ec; --papel:#f6f4ee; --tinta:#16231f; --suave:#4c5b56; --linea:#d8e2dd; --ambar:#c8871b; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; font-size: 18px; line-height: 1.6; -webkit-font-smoothing: antialiased; background: #fff; color: var(--tinta); overflow-wrap: anywhere; }
img { max-width: 100%; }
a { color: var(--verde); }
.cabecera { background: var(--papel); border-bottom: 1px solid var(--linea); }
.portada { max-width: 1040px; margin: 0 auto; padding: 28px 24px 56px; }
.migas { font-size: 15px; color: var(--suave); margin-bottom: 26px; }
.marca { display: flex; align-items: center; gap: 16px; margin-bottom: 22px; }
.marca img { width: 72px; height: 72px; border-radius: 18px; box-shadow: 0 6px 18px rgba(10,79,64,.25); }
.marca span { font-weight: 700; font-size: 22px; color: var(--verde2); }
h1 { font-size: 44px; line-height: 1.1; margin: 0 0 16px; color: var(--verde2); font-weight: 800; letter-spacing: -.01em; max-width: 24ch; }
h2 { font-size: 30px; line-height: 1.2; margin: 0 0 22px; color: var(--verde2); }
h2.org { margin-top: 36px; }
h2.org:first-child { margin-top: 0; }
h3 { font-size: 19px; margin: 22px 0 8px; color: var(--verde2); }
.filete { width: 64px; height: 6px; border-radius: 3px; margin: 0 0 22px; background: var(--ambar); }
.lema { font-size: 20px; color: var(--suave); margin: 0 0 24px; max-width: 60ch; }
.nota { font-size: 15px; color: var(--suave); margin-top: 14px; }
.tiendas { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; }
.tiendas img { height: 54px; width: auto; display: block; }
.bloque { max-width: 1040px; margin: 0 auto; padding: 56px 24px; }
.gris { background: var(--papel); max-width: none; }
.gris > * { max-width: 992px; margin-left: auto; margin-right: auto; }
.cifras { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 22px; }
.cifra { background: var(--menta); border-radius: 14px; padding: 18px 20px; }
.cifra b { display: block; font-size: 34px; line-height: 1.1; color: var(--verde2); }
.cifra span { font-size: 16px; color: var(--suave); }
.formato { font-size: 16px; color: var(--suave); margin: 0 0 26px; }
.ventajas { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
.ventaja { background: #fff; border: 1px solid var(--linea); border-left: 5px solid var(--verde); border-radius: 14px; padding: 22px; }
.ventaja b { display: block; font-size: 19px; margin-bottom: 6px; }
.ventaja p { margin: 0; font-size: 16px; color: var(--suave); }
.examenes { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.examenes li { background: #fff; border: 1px solid var(--linea); border-radius: 10px; padding: 10px 14px; font-size: 16px; }
.anio { display: inline-block; min-width: 52px; font-weight: 800; color: var(--verde2); }
details > summary { cursor: pointer; font-weight: 700; color: var(--verde); }
.temario ol { font-size: 16px; padding-left: 28px; }
.temario li { margin-bottom: 6px; }
.pregunta { background: #fff; border: 1px solid var(--linea); border-radius: 14px; padding: 18px 22px; margin-bottom: 16px; }
.enunciado { font-weight: 700; margin: 0 0 10px; }
.enunciado span { color: var(--ambar); }
.opciones { list-style: none; padding: 0; margin: 0 0 10px; font-size: 16px; }
.opciones li { padding: 6px 10px; border-radius: 8px; }
.opciones li.ok { background: var(--menta); color: var(--verde2); font-weight: 700; }
.opciones li.ok::after { content: " ✓"; }
.pregunta details p { font-size: 16px; color: var(--suave); margin: 8px 0 0; }
.fuente { font-style: italic; }
.fuentes { font-size: 16px; padding-left: 20px; }
.fuentes li { margin-bottom: 10px; }
.faq { background: #fff; border: 1px solid var(--linea); border-radius: 12px; padding: 14px 18px; margin-bottom: 12px; }
.faq p { margin: 8px 0 0; font-size: 16px; color: var(--suave); }
.grupos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px 24px; }
.grupo ul { margin: 0; padding-left: 18px; font-size: 16px; }
.tarjetas { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.tarjeta { display: flex; flex-direction: column; gap: 4px; text-decoration: none; color: var(--tinta); background: #fff; border: 1px solid var(--linea); border-left: 5px solid var(--verde); border-radius: 14px; padding: 18px 20px; }
.tarjeta:hover, .tarjeta:focus-visible { border-color: var(--verde); box-shadow: 0 8px 22px rgba(10,79,64,.12); }
.tarjeta b { font-size: 18px; color: var(--verde2); }
.tarjeta .sub { font-size: 15px; color: var(--suave); }
.tarjeta .datos { font-size: 14px; color: var(--verde); font-weight: 600; }
.oficial { background: #fff8e6; border: 1px solid #ecd9a4; border-radius: 14px; padding: 18px 22px; font-size: 16px; color: #5b4a1c; margin-top: 32px; }
footer { background: var(--papel); border-top: 1px solid var(--linea); color: var(--suave); }
footer div { max-width: 1040px; margin: 0 auto; padding: 28px 24px 40px; display: flex; flex-wrap: wrap; gap: 10px 28px; font-size: 15px; }
@media (max-width: 820px) {
  h1 { font-size: 32px; }
  h2 { font-size: 25px; }
  .bloque { padding: 40px 20px; }
  .cifras, .ventajas, .grupos, .tarjetas { grid-template-columns: 1fr; }
}
"""


def sitemap(datos):
    urls = [(SITIO + "/", "monthly", "1.0", None), (BASE + "/", "monthly", "0.8", FECHA),
            (BASE + "/oposiciones/", "monthly", "0.8", FECHA)]
    urls += [(f"{BASE}/{d['slug']}/", "monthly", "0.7", FECHA) for d in sorted(datos, key=lambda x: x["orden"])]
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, freq, prio, mod in urls:
        out.append("  <url>")
        out.append(f"    <loc>{loc}</loc>")
        if mod:
            out.append(f"    <lastmod>{mod}</lastmod>")
        out.append(f"    <changefreq>{freq}</changefreq>")
        out.append(f"    <priority>{prio}</priority>")
        out.append("  </url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)


def main():
    datos, organismos = preparar()
    destino = os.path.join(RAIZ, "apps", "merito")
    escribir(os.path.join(destino, "merito.css"), CSS)
    for d in datos:
        escribir(os.path.join(destino, d["slug"], "index.html"), pagina(d, datos, organismos))
        print(f"{d['slug']:45} temas {len(d['temas']):3}  preguntas {d['total']:6}  exámenes {len(d['sesiones']):3}")
    escribir(os.path.join(destino, "oposiciones", "index.html"), indice(datos, organismos))
    escribir(os.path.join(RAIZ, "sitemap.xml"), sitemap(datos))
    print(f"{len(datos)} páginas, índice, CSS y sitemap.")


if __name__ == "__main__":
    main()
