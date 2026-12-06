#!/usr/bin/env python3
"""Aplica el marco común (cabecera y pie) a todas las páginas de propitae.es.

Una sola fuente:
  tools/cabecera.html  → la cabecera de todas las páginas
  tools/pie.html       → el pie de todas las páginas
  assets/css/marco.css → sus estilos

Uso:  python3 tools/marco.py
Cambia la cabecera o el pie en esos archivos, ejecuta esto y queda igual en toda la web.
tools/generar.py usa las mismas plantillas para el blog y los inmuebles.
"""
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CABECERA = (RAIZ / 'tools' / 'cabecera.html').read_text(encoding='utf-8').strip()
PIE = (RAIZ / 'tools' / 'pie.html').read_text(encoding='utf-8').strip()
CSS = '/assets/css/marco.css?v=20261206'
PUENTE = '/assets/css/puente.css?v=20261206'  # va el último: traduce los estilos antiguos a la Biblioteca

# qué entrada del menú se marca en cada sección
SECCIONES = {'vender': '/vender/', 'personal-shopper': '/personal-shopper/', 'financiacion': '/financiacion/',
             'gestiones': '/gestiones/', 'blog': '/blog/'}
EXCLUIR = {'vender/guia/index.html'}  # redirecciones sin maqueta

RE_CAB = re.compile(r'<header class="site-header">.*?</header>', re.S)
RE_PIE = re.compile(r'<footer\b[^>]*>.*?</footer>', re.S)


def cabecera(ruta_rel):
    seccion = ruta_rel.split('/')[0] if '/' in ruta_rel else ''
    html = CABECERA
    actual = SECCIONES.get(seccion)
    if actual:
        html = html.replace(f'<a href="{actual}">', f'<a href="{actual}" aria-current="page">', 1)
    return html


def aplicar(p):
    ruta = p.relative_to(RAIZ).as_posix()
    s = p.read_text(encoding='utf-8')
    o = s
    if RE_CAB.search(s):
        s = RE_CAB.sub(lambda m: cabecera(ruta), s, count=1)
    if RE_PIE.search(s):
        s = RE_PIE.sub(lambda m: PIE, s, count=1)
    # estilos del marco, una sola vez, justo antes de </head>
    s = re.sub(r'\s*<link rel="stylesheet" href="[^"]*(?:marco|puente)\.css[^"]*">', '', s)
    s = s.replace('</head>', f'<link rel="stylesheet" href="{CSS}">\n<link rel="stylesheet" href="{PUENTE}">\n</head>', 1)
    if s != o:
        p.write_text(s, encoding='utf-8')
        return True
    return False


def paginas():
    for p in sorted(RAIZ.rglob('*.html')):
        r = p.relative_to(RAIZ).as_posix()
        if r.startswith(('.git/', 'tools/', 'node_modules/')) or r in EXCLUIR:
            continue
        if '<html' not in p.read_text(encoding='utf-8')[:400].lower():
            continue
        yield p


if __name__ == '__main__':
    cambios = [p.relative_to(RAIZ).as_posix() for p in paginas() if aplicar(p)]
    print(f'{len(cambios)} páginas con el marco al día')
