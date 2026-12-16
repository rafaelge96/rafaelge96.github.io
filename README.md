# rafaelge96.github.io

Portafolio personal de **Rafael González Escobar** — Senior Software Engineer.
Publicado con GitHub Pages en <https://rafaelge96.github.io>.

## Cómo está hecho

- Un solo `index.html` con el CSS y el JS en línea: **sin dependencias, sin build, sin frameworks**.
- Tipografía del sistema y paleta propia (blanco + azul pizarra, la misma del CV) con variables CSS.
- Animaciones con `IntersectionObserver` y respeto por `prefers-reduced-motion`.
- Diagrama de arquitectura en SVG inline, con `aria-label` descriptivo.
- SEO: metadatos Open Graph, `sitemap.xml`, `robots.txt` y datos estructurados JSON-LD (`Person`).

## Estructura

```
index.html                 el portafolio completo
404.html                   página de error con la misma identidad
icon.svg                   monograma (favicon)
assets/og.png              imagen para redes (1200x630)
assets/apple-touch-icon.png
assets/cv_*.pdf            CV descargable
assets/apps/               iconos de mis apps
proyectos/android/          logos de los proyectos de cliente
scripts/gen_og.py          regenera og.png y el touch icon
scripts/gen_merito_oposiciones.py  páginas de Mérito por oposición (apps/merito/<slug>/, índice, CSS y sitemap)
scripts/gen_juramento_web.py  capturas, imagen al compartir e icono de la página de Juramento (apps/juramento/img/)
sitemap.xml, robots.txt
```

## Regenerar las imágenes

```bash
python3 scripts/gen_og.py
```

Requiere Pillow (`pip3 install --user Pillow`).

## Páginas de Mérito por oposición

```bash
python3 scripts/gen_merito_oposiciones.py [ruta-a-OpoIA]
```

Lee el catálogo, el temario, las preguntas y los exámenes oficiales del repo de la app
(por defecto `~/AndroidStudioProjects/Apps/OpoIA`) y genera una página por oposición en
`apps/merito/<slug>/`, el índice `apps/merito/oposiciones/`, `apps/merito/merito.css` y
`sitemap.xml`. Si cambia el CSS, sube `VCSS` en el script.
