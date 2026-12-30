"""Mapa para buscadores: fechas reales, fotos en las fichas y clave de IndexNow.  python3 test/buscadores_test.py (después de generar.py)"""
import json, pathlib, re, sys
from xml.etree import ElementTree as ET

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'tools'))
import avisar  # noqa: E402

N, I = '{http://www.sitemaps.org/schemas/sitemap/0.9}', '{http://www.google.com/schemas/sitemap-image/1.1}'
urls = ET.parse(RAIZ / 'sitemap.xml').getroot().findall(N + 'url')
fichas = [u for u in urls if re.search(r'/(inmuebles|en/properties)/.+/$', u.find(N + 'loc').text)]
assert fichas
for u in fichas:
    fotos = u.findall(f'{I}image/{I}loc')
    assert fotos, u.find(N + 'loc').text
    for f in fotos: assert (RAIZ / f.text.replace('https://propitae.es/', '')).exists(), f.text
    assert (RAIZ / u.find(N + 'loc').text.replace('https://propitae.es/', '') / 'index.html').exists()
assert len({u.find(N + 'lastmod').text for u in fichas}) > 5, 'todas las fichas con la misma fecha: no es la del cambio'
assert (RAIZ / f'{avisar.CLAVE}.txt').read_text() == avisar.CLAVE
assert set(avisar.direcciones(hoy='1999-01-01')) == set() and len(avisar.direcciones(todo=True)) == len(urls)
print(f'bien: {len(urls)} páginas, {len(fichas)} fichas con sus fotos')
