#!/usr/bin/env python3
"""Propitae · ficheros para portales (30/12/2026). Los portales leen estas direcciones y se ponen al día solos.

  https://propitae.es/portales/inmuebles.xml   formato Kyero 3, el que más portales admiten (1001portales, Onora…)
  https://propitae.es/portales/pinterest.xml   RSS para Pinterest: un pin por casa, con enlace a su ficha

  python3 tools/portales.py             → escribe los ficheros y las fotos en JPG que falten (portales/fotos)
  python3 tools/portales.py --comprobar → solo revisa, sin escribir

Todo sale de inmuebles/red.json (altas, bajas y precios de cada día). Reglas:
  - a los portales solo van casas a la venta CON letra del certificado energético (es obligatoria en los anuncios)
    y sin obra en marcha: 22 el primer día. Las más baratas, primero: si el portal corta por número, entran esas;
  - ni calle con número, ni compañero, ni referencia de Huspy: solo la referencia de Propitae;
  - los pines no llevan precio, porque Pinterest no los cambia cuando baja.
"""
import datetime, email.utils, json, pathlib, sys
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'tools'))
import ingles, red  # noqa: E402

WEB = 'https://propitae.es'
SALIDA = RAIZ / 'portales'
N_FOTOS = 8
CORREO, TELEFONO = 'hola@propitae.es', '+34665288919'
KYERO = {'Chalet adosado': 'town house', 'Ático': 'apartment', 'Casa': 'villa', 'Chalet': 'villa', 'Chalet independiente': 'villa', 'Chalet pareado': 'villa'}
CIERRE = 'Al comprador no se le cobra comisión. Más fotos y visitas: {}'
CIERRE_EN = 'Buyers pay no agency commission. More photos and viewings: {}'


def casas():
    crudos = {x['ref']: x for x in red.leer()}
    portadas = json.loads((RAIZ / 'tools/redes/portadas.json').read_text(encoding='utf-8'))
    out = []
    for f in red.fichas():
        if f['estado'] != 'En venta': continue
        x, orden = crudos[f['ref']], [c for c, _ in f['fotos']]
        p = f"{portadas.get(f['ref'], 1):02d}"
        if p in orden: orden.insert(0, orden.pop(orden.index(p)))
        out.append((f, x, orden))
    return out


def va_a_portales(f):
    return bool(f['certificado']) and f['conservacion'] != 'En reforma' and len(f['fotos']) >= 5


def texto(f):
    return '\n\n'.join([f['entrada'], *f['descripcion'], f"Certificado energético: {f['certificado']}. Ref. {f['ref']}.",
                        CIERRE.format(f"{WEB}/inmuebles/{f['slug']}/")])


def texto_en(f, en):
    return '\n\n'.join([en['entrada'], *en['descripcion'], f"Energy rating: {f['certificado']}. Ref. {f['ref']}.",
                        CIERRE_EN.format(f"{WEB}/en/properties/{f['slug']}/")])


def hijo(padre, tag, valor=None):
    e = ET.SubElement(padre, tag)
    if valor is not None: e.text = str(valor)
    return e


def kyero(lista):
    raiz = ET.Element('root')
    hijo(hijo(raiz, 'kyero'), 'feed_version', 3)
    for f, x, orden in sorted(lista, key=lambda c: c[0]['precio']):
        en = ingles.ficha_red(x, f)
        p = hijo(raiz, 'property')
        # la fecha solo sirve para que el portal vea que algo cambió: alta, y el precio a modo de segundos
        n = f['precio'] // 100 % 86400
        hijo(p, 'id', f['ref'])
        hijo(p, 'date', f"{f['fecha']} {n // 3600:02d}:{n // 60 % 60:02d}:{n % 60:02d}")
        hijo(p, 'ref', f['ref'])
        hijo(p, 'price', f['precio']); hijo(p, 'currency', 'EUR'); hijo(p, 'price_freq', 'sale')
        hijo(p, 'new_build', 0)
        hijo(p, 'type', KYERO.get(f['tipo'], 'apartment'))
        hijo(p, 'town', f['municipio']); hijo(p, 'province', 'Madrid'); hijo(p, 'country', 'spain')
        hijo(p, 'location_detail', red.lugar(x)[0])
        hijo(p, 'beds', f['habitaciones'] or 0); hijo(p, 'baths', f['banos'] or 0)
        hijo(p, 'pool', int(any('iscina' in c for c in f['comodidades'])))
        hijo(hijo(p, 'surface_area'), 'built', f['superficie'])
        hijo(hijo(p, 'energy_rating'), 'consumption', f['certificado'])
        u = hijo(p, 'url'); hijo(u, 'es', f"{WEB}/inmuebles/{f['slug']}/"); hijo(u, 'en', f"{WEB}/en/properties/{f['slug']}/")
        d = hijo(p, 'desc'); hijo(d, 'es', texto(f)); hijo(d, 'en', texto_en(f, en))
        fe = hijo(p, 'features')
        for c in f['comodidades']: hijo(fe, 'feature', c)
        hijo(p, 'email', CORREO); hijo(p, 'contact_number', TELEFONO); hijo(p, 'whatsapp_number', TELEFONO)
        im = hijo(p, 'images')
        for k, c in enumerate(orden[:N_FOTOS], 1):
            i = hijo(im, 'image'); i.set('id', str(k)); hijo(i, 'url', f"{WEB}/portales/fotos/{f['ref']}-{c}.jpg")
    ET.indent(raiz)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(raiz, encoding='unicode') + '\n'


def para_pinterest(lista):
    """Las casas con fotos flojas (la misma lista que usan las redes) no van a Pinterest: allí manda la foto."""
    flojas = set(json.loads((RAIZ / 'tools/redes/fotos-flojas.json').read_text(encoding='utf-8'))['refs'])
    return [c for c in lista if c[0]['ref'] not in flojas]


def pinterest(lista):
    items = []
    for f, x, _ in sorted(lista, key=lambda c: (c[0]['fecha'] or '', c[0]['ref'])):
        url = f"{WEB}/inmuebles/{f['slug']}/"
        dia = datetime.datetime.fromisoformat(f['fecha']).replace(hour=8, tzinfo=datetime.timezone.utc)
        aviso = ' Imágenes orientativas: está en reforma.' if f['conservacion'] == 'En reforma' else ''
        cert = f" Certificado energético: {f['certificado']}." if f['certificado'] else ''
        items.append(f"""  <item>
    <title>{escape(f['titulo_seo'][:100])}</title>
    <link>{url}</link>
    <guid isPermaLink="true">{url}</guid>
    <pubDate>{email.utils.format_datetime(dia)}</pubDate>
    <description>{escape(f['entrada'] + aviso + cert + ' Precio, gastos y todas las fotos en la ficha.')}</description>
    <enclosure url="{WEB}/portales/fotos/{f['ref']}-pin.jpg" type="image/jpeg" length="{tam(f['ref'])}"/>
  </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>Propitae · Inmuebles en venta en Madrid</title>
  <link>{WEB}/inmuebles/</link>
  <description>Inmuebles en venta en Madrid, cada día.</description>
  <language>es-ES</language>
{chr(10).join(items)}
</channel>
</rss>
"""


def tam(ref):
    p = SALIDA / 'fotos' / f'{ref}-pin.jpg'
    return p.stat().st_size if p.exists() else 0


def fotos(todas, portales):
    """JPG para los portales (muchos no admiten webp) y un pin vertical por casa: dos fotos, una sobre otra."""
    from PIL import Image, ImageOps
    carpeta = SALIDA / 'fotos'; carpeta.mkdir(parents=True, exist_ok=True)
    abrir = lambda f, c: Image.open(RAIZ / 'inmuebles' / f['slug'] / 'fotos' / f'{c}.webp').convert('RGB')
    vale, nuevas = set(), 0
    for f, _, orden in portales:
        for c in orden[:N_FOTOS]:
            d = carpeta / f"{f['ref']}-{c}.jpg"; vale.add(d.name)
            if d.exists(): continue
            im = abrir(f, c); im.thumbnail((1024, 1024)); im.save(d, 'JPEG', quality=74, optimize=True, progressive=True); nuevas += 1
    for f, _, orden in todas:
        d = carpeta / f"{f['ref']}-pin.jpg"; vale.add(d.name)
        if d.exists(): continue
        pin = Image.new('RGB', (1000, 1500), 'white')
        otra = next((c for c, pie in f['fotos'] if c != orden[0] and not pie.endswith('otra vista') and 'foto' not in pie), orden[len(orden) // 2])
        pin.paste(ImageOps.fit(abrir(f, orden[0]), (1000, 746)), (0, 0)); pin.paste(ImageOps.fit(abrir(f, otra), (1000, 746)), (0, 754))
        pin.save(d, 'JPEG', quality=78, optimize=True, progressive=True); nuevas += 1
    for viejo in carpeta.glob('*.jpg'):
        if viejo.name not in vale: viejo.unlink()
    return nuevas


def comprobar(xml, rss, n_portales, n_todas):
    k, r = ET.fromstring(xml), ET.fromstring(rss)
    ps = k.findall('property')
    assert len(ps) == n_portales and len(r.findall('.//item')) == n_todas
    assert len({p.findtext('id') for p in ps}) == len(ps), 'refs repetidas'
    for p in ps:
        assert p.findtext('energy_rating/consumption') in tuple('ABCDEFG'), p.findtext('ref') + ': sin letra'
        assert int(p.findtext('price')) > 0 and p.findtext('town') and p.findtext('desc/es') and p.findtext('desc/en') and len(p.findall('images/image')) >= 5
    for malo in ('huspy.com', 'huspy.net', 'advisors'):
        assert malo not in xml and malo not in rss, malo


def main():
    vivas = casas(); portales, todas = [c for c in vivas if va_a_portales(c[0])], para_pinterest(vivas)
    if '--comprobar' in sys.argv:
        comprobar(kyero(portales), pinterest(todas), len(portales), len(todas)); print('portales: bien'); return
    n = fotos(todas, portales)
    xml, rss = kyero(portales), pinterest(todas)
    comprobar(xml, rss, len(portales), len(todas))
    (SALIDA / 'inmuebles.xml').write_text(xml, encoding='utf-8'); (SALIDA / 'pinterest.xml').write_text(rss, encoding='utf-8')
    print(f'Portales: {len(portales)} casas, {len(todas)} pines, {n} fotos nuevas')


if __name__ == '__main__':
    main()
