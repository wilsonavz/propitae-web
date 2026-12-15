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
BIB = '/assets/biblioteca/v1/biblioteca.css?v=2'  # copia local de la Biblioteca: no depende de Cloudflare en los partidos
CSS = '/assets/css/propitae.css?v=20261215a'  # una sola hoja propia (tools/estilos.py)
# hojas y letras del diseño anterior que ya no carga ninguna página
RE_VIEJO = re.compile(r'\s*<link rel="(?:stylesheet|preload)" href="[^"]*(?:base|extras|captacion|marco|puente|fonts|propitae)\.css[^"]*">'
                      r'|\s*<link rel="preload" href="[^"]*/fonts/[^"]*"[^>]*>'
                      r'|\s*<link rel="stylesheet" href="(?:https://biblioteca\.clickia\.io|/assets/biblioteca)/v1/biblioteca\.css[^"]*">')
RE_EM_TITULAR = re.compile(r'(<h[12][^>]*>)(.*?)(</h[12]>)', re.S)

# qué entrada del menú se marca en cada sección
SECCIONES = {'vender': '/vender/', 'personal-shopper': '/personal-shopper/', 'financiacion': '/financiacion/',
             'gestiones': '/gestiones/', 'blog': '/blog/'}
EXCLUIR = {'vender/guia/index.html'}  # redirecciones sin maqueta

RE_CAB = re.compile(r'<header class="site-header[^"]*">.*?</header>', re.S)
RE_PIE = re.compile(r'<footer\b[^>]*>.*?</footer>', re.S)


PUERTA = ('<svg viewBox="16 4 32 56" aria-hidden="true"><path d="M16 60V20A16 16 0 0 1 34 4.13V60Z"/>'
          '<path d="M40 6.14A16 16 0 0 1 48 20V60H40Z"/></svg>')
NOMBRES = {'vender': 'Vender', 'personal-shopper': 'Comprar', 'financiacion': 'Financiación', 'gestiones': 'Gestiones',
           'inmuebles': 'Inmuebles', 'equipo': 'Equipo', 'blog': 'Blog', 'cita': 'Contactar', 'dossier': 'Dosieres',
           'herramientas': 'Herramientas', 'ayuda': 'Ayuda', 'aviso-legal': 'Aviso legal', 'privacidad': 'Privacidad',
           'cookies': 'Cookies', 'gracias': 'Gracias'}


def camino(ruta_rel):
    """Camino del pie, como el de Apple: [puerta] › Propitae › Sección. La puerta lleva a la casa (wilson.clickia.io)."""
    seccion = ruta_rel.split('/')[0] if '/' in ruta_rel else ''
    partes = [f'<li><a class="b-puerta" href="https://wilson.clickia.io/" aria-label="Wilson Vásquez">{PUERTA}</a></li>']
    nombre = NOMBRES.get(seccion)
    if nombre:
        partes += ['<li><a href="/">Propitae</a></li>', f'<li><a href="/{seccion}/" aria-current="page">{nombre}</a></li>']
    else:
        partes += ['<li><a href="/" aria-current="page">Propitae</a></li>']
    return '<ol class="b-camino" aria-label="Estás en">' + ''.join(partes) + '</ol>'


def pie(ruta_rel):
    return PIE.replace('{CAMINO}', camino(ruta_rel))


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
        s = RE_PIE.sub(lambda m: pie(ruta), s, count=1)
    # estilos del marco, una sola vez, justo antes de </head>
    s = RE_VIEJO.sub('', s)
    s = s.replace('</head>', f'<link rel="stylesheet" href="{BIB}">\n<link rel="stylesheet" href="{CSS}">\n</head>', 1)
    # en los titulares no hay palabras de adorno: el texto va seguido
    s = RE_EM_TITULAR.sub(lambda m: m.group(1) + re.sub(r'</?(?:em|i)\b[^>]*>', '', m.group(2)) + m.group(3), s)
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
