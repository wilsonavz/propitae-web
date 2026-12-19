#!/usr/bin/env python3
"""Propitae · español e inglés en propitae.es.

Una sola fuente para saber qué página en español tiene su pareja en inglés:
  - el selector de idioma (bandera ES/EN) de la cabecera, que lo pone tools/marco.py
  - las etiquetas hreflang de cada página (para Google)
  - el paso automático al inglés de quien entra desde fuera de un país de habla hispana:
    hoy lo hace assets/js/site.js en el navegador (la web la sirve GitHub Pages); el Worker
    src/idioma.js hace lo mismo en el servidor si la web pasa a Cloudflare (lee src/pares.json)

Las páginas en inglés viven en /en/. Las fijas (portada, comprar, hipoteca, contacto) se
editan a mano; el catálogo y las fichas de /en/properties/ las hace tools/ingles.py.
"""
import json
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent

# página en español → su pareja en inglés
PARES = {
    '/': '/en/',
    '/inmuebles/': '/en/properties/',
    '/personal-shopper/': '/en/buy/',
    '/financiacion/': '/en/mortgage/',
    '/cita/': '/en/contact/',
}
FICHAS = ('/inmuebles/', '/en/properties/')  # /inmuebles/<ficha>/ ↔ /en/properties/<ficha>/
INGLES = {v: k for k, v in PARES.items()}

BANDERA = {'es': '/assets/img/banderas/es.svg', 'en': '/assets/img/banderas/us.svg'}


def url_de(ruta_rel):
    """«financiacion/index.html» → «/financiacion/»"""
    r = '/' + ruta_rel
    if r.endswith('index.html'):
        r = r[:-len('index.html')]
    return r


def es_ingles(url):
    return url == '/en/' or url.startswith('/en/')


def pareja(url):
    """La misma página en el otro idioma, o None si no tiene."""
    if url in PARES:
        return PARES[url]
    if url in INGLES:
        return INGLES[url]
    es, en = FICHAS
    for a, b in ((es, en), (en, es)):
        if url.startswith(a) and url != a and url.count('/') == a.count('/') + 1:
            return b + url[len(a):]
    return None


def selector(url):
    """Botón de la cabecera: lleva a la otra versión (o a la portada del otro idioma)."""
    otra = pareja(url)
    if es_ingles(url):
        destino, lang, texto, nombre = otra or '/', 'es', 'ES', 'Ver en español'
    else:
        destino, lang, texto, nombre = otra or '/en/', 'en', 'EN', 'View in English'
    marca = ' data-pareja' if otra else ''  # la página tiene su gemela: assets/js/site.js puede llevar al inglés solo
    return (f'<a class="b-idioma" href="{destino}" hreflang="{lang}" lang="{lang}" data-idioma="{lang}"{marca} aria-label="{nombre}">'
            f'<img src="{BANDERA[lang]}" alt="" width="18" height="12">{texto}</a>')


def hreflang(url):
    """Las etiquetas alternate de una página con pareja (vacío si no tiene)."""
    otra = pareja(url)
    if not otra:
        return ''
    es, en = (otra, url) if es_ingles(url) else (url, otra)
    web = 'https://propitae.es'
    return (f'<link rel="alternate" hreflang="es" href="{web}{es}">\n'
            f'<link rel="alternate" hreflang="en" href="{web}{en}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{web}{es}">')


def escribir_pares():
    """src/pares.json para el Worker: solo las fijas; las fichas van por regla."""
    destino = RAIZ / 'src' / 'pares.json'
    destino.parent.mkdir(exist_ok=True)
    datos = {'pares': PARES, 'fichas': list(FICHAS)}
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    escribir_pares()
    print('src/pares.json al día')
