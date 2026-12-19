#!/usr/bin/env python3
"""Propitae · catálogo y fichas en inglés (/en/properties/).

Lo llama tools/generar.py después de hacer el catálogo en español, con los mismos datos:
  - inmuebles de la red (inmuebles/red.json): el texto en inglés se escribe aquí a partir de los
    datos de Huspy, igual que red.py lo hace en español (nunca se copia el anuncio).
  - inmuebles propios (inmuebles/inmuebles.json): usan su bloque "en" (título, textos, rasgos…).
    Si un inmueble propio no lo tiene todavía, su ficha sale con los datos en inglés y la
    descripción en español, avisada.
Las fotos no se copian: las fichas en inglés usan las de /inmuebles/<ficha>/fotos/.
"""
import json
import re

import generar as G
import red as R

WEB = G.WEB
E = G.E
WA = G.WA
VIVOS = ('En venta',)


def eur(n):
    return f'€{n:,.0f}'


def num(n):
    return f'{n:,.0f}'


def mas(n, uno, varios):
    return f'{n} {uno if n == 1 else varios}'


def wa_url(texto):
    return f'https://wa.me/{WA}?text=' + re.sub(r'[^A-Za-z0-9\-_.~]', lambda m: ''.join(f'%{b:02X}' for b in m.group(0).encode()), texto)


# ---------------------------------------------------------------- vocabulario (el mismo que red.py, en inglés)
TIPOS = {'Piso': 'Apartment', 'Dúplex': 'Duplex', 'Ático': 'Penthouse', 'Estudio': 'Studio', 'Loft': 'Loft',
         'Bajo': 'Ground-floor apartment', 'Tríplex': 'Triplex', 'Chalet': 'House', 'Chalet independiente': 'Detached house',
         'Chalet pareado': 'Semi-detached house', 'Chalet adosado': 'Townhouse', 'Casa': 'House', 'Casa de campo': 'Country house',
         'Casa rústica': 'Rustic house', 'Vivienda': 'Home', 'Local comercial': 'Retail space', 'Casa independiente': 'Detached house'}
ESTADO = {'Como nuevo': 'As new', 'En reforma': 'Being renovated', 'Para reformar': 'Needs renovation', 'Obra nueva': 'New build',
          'Buen estado': 'Good condition', 'Reformado': 'Renovated'}
LIBRE = {'Se entrega libre': 'Delivered vacant', 'Libre, para entrar a vivir': 'Vacant, ready to move in',
         'Alquilado, con inquilino': 'Rented, with tenant', 'Al terminar la reforma': 'When the renovation is finished',
         'Libre de inquilinos': 'No tenants', 'Disponible': 'Available'}
ORIENTA = {'NORTH': 'north', 'SOUTH': 'south', 'EAST': 'east', 'WEST': 'west', 'NORTH_EAST': 'north-east',
           'NORTH_WEST': 'north-west', 'SOUTH_EAST': 'south-east', 'SOUTH_WEST': 'south-west'}
COMODIDAD = {
    'Aire acondicionado': 'Air conditioning', 'Ascensor': 'Lift', 'Terraza': 'Terrace', 'Balcón': 'Balcony',
    'Armarios empotrados': 'Built-in wardrobes', 'Cocina equipada': 'Fitted kitchen', 'Trastero': 'Storage room',
    'Plaza de garaje': 'Parking space', 'Piscina comunitaria': 'Shared pool', 'Accesible': 'Accessible',
    'Se admiten mascotas': 'Pets allowed', 'Vistas a la sierra': 'Mountain views', 'Piscina': 'Pool',
    'Piscina privada': 'Private pool', 'Jardín': 'Garden', 'Jardín privado': 'Private garden',
    'Zonas verdes comunitarias': 'Shared gardens', 'Gimnasio comunitario': 'Shared gym', 'Gimnasio': 'Gym',
    'Conserjería': 'Concierge', 'Portero': 'Doorman', 'Seguridad': 'Security', 'Videoportero': 'Video intercom',
    'Alarma': 'Alarm', 'Chimenea': 'Fireplace', 'Calefacción': 'Heating', 'Edificio clásico': 'Classic building',
    'Pista de pádel': 'Padel court', 'Pista de tenis': 'Tennis court', 'Zona infantil': 'Playground',
    'Lavadero': 'Laundry room', 'Patio': 'Patio', 'Azotea': 'Roof terrace', 'Solárium': 'Solarium',
    'Buhardilla': 'Attic', 'Suelo radiante': 'Underfloor heating', 'Placas solares': 'Solar panels', 'Barbacoa': 'Barbecue',
}
CALEFACCION = {'CENTRALISED': 'central', 'AUTONOMOUS': 'individual', 'INDIVIDUAL': 'individual', 'CENTRAL': 'central', 'COMMUNITY': 'central'}
COMBUSTIBLE = {'NATURAL_GAS': 'natural gas', 'GAS': 'gas', 'ELECTRIC': 'electric', 'ELECTRICITY': 'electric',
               'HEAT_PUMP': 'heat pump', 'AEROTHERMAL': 'aerothermal', 'DIESEL': 'diesel', 'OIL': 'diesel',
               'PELLET': 'pellet', 'SOLAR': 'solar', 'SOLAR_THERMAL': 'solar thermal'}
RASGOS = {  # título en español (red.py) → (título, explicación) en inglés
    'Terraza': ('Terrace', 'Outdoor space to eat, read or enjoy the sun.'),
    'Jardín privado': ('Private garden', 'Your own green space, right at home.'),
    'Jardín': ('Garden', 'Green space and fresh air at home.'),
    'Piscina privada': ('Private pool', 'Madrid summers, at home.'),
    'Piscina comunitaria': ('Shared pool', 'For the summer, without the upkeep of your own.'),
    'Piscina': ('Pool', 'For Madrid summers.'),
    'Plaza de garaje': ('Parking space', 'Parking is no longer a problem.'),
    'Ascensor': ('Lift', 'Easy with shopping, strollers and the years ahead.'),
    'Trastero': ('Storage room', 'Room for bikes, suitcases and seasonal things.'),
    'Aire acondicionado': ('Air conditioning', 'Cool in summer, no extra work or cost.'),
    'Gimnasio en el edificio': ('Gym in the building', 'Train without leaving home.'),
    'Portero': ('Doorman', 'Peace of mind, and someone to collect your parcels.'),
    'Balcón': ('Balcony', 'Light and fresh air all year round.'),
    'Armarios empotrados': ('Built-in wardrobes', 'Storage without losing space.'),
    'Cocina equipada': ('Fitted kitchen', 'Ready to cook from day one.'),
    'Edificio clásico': ('Classic building', 'The charm of a traditional Madrid building.'),
    'Vistas a la sierra': ('Mountain views', 'Open views from home.'),
    'Con mascotas': ('Pets welcome', 'Your dog or cat is welcome.'),
    'Zonas verdes': ('Green areas', 'Shared gardens for a walk or for the kids.'),
    'Exterior': ('Exterior-facing', 'Natural light and street views.'),
    'Para entrar a vivir': ('Ready to move in', 'No works, no surprises.'),
    'A tu gusto': ('Make it yours', 'Renovate it exactly the way you want.'),
}
AREAS = {'Madrid capital': 'Madrid city', 'Zona norte': 'North', 'Zona este': 'East', 'Guadalajara': 'Guadalajara',
         'Oeste y sierra': 'West and mountains'}


# ---------------------------------------------------------------- ficha de la red en inglés
def ficha_red(x, es):
    """es: la ficha en español que hace red.py (mismos datos ya interpretados)."""
    nombre = TIPOS.get(es['tipo'], 'Home')
    barrio, distrito, muni = R.lugar(x)
    calle = R.calle_publica(x)
    casa = x.get('tipo') in R.CASAS or x.get('padre') == 'HOUSE'
    dorm, banos, m2, precio = x.get('dorm') or 0, x.get('banos') or 0, x.get('m2') or 0, x['precio']
    amen = set(x.get('amen') or [])
    sitio = barrio if barrio == muni else f'{barrio}, {muni}'
    hab = mas(dorm, 'bedroom', 'bedrooms') if dorm else ''
    donde = f'{calle}, {sitio}' if calle else sitio
    titulo = f'{nombre} for sale in {barrio}'
    remate = f'with {hab}' if hab else (f'of {num(m2)} m²' if m2 else '')
    titulo_seo = f'{hab + " " if hab else ""}{nombre.lower() if hab else nombre} for sale in {donde}'
    titulo_seo = titulo_seo[:1].upper() + titulo_seo[1:]
    estado = ESTADO.get(es.get('conservacion') or '', '')
    disp = LIBRE.get(es.get('disponibilidad') or '', '')
    extras = [COMODIDAD[R.COMODIDAD[a]].lower() for a in ('TERRACE', 'PRIVATE_POOL', 'PRIVATE_GARDEN', 'GARDEN', 'PARKING_SPACE', 'PUBLIC_POOL', 'ELEVATOR', 'STORAGE_ROOM')
              if a in amen and (casa or a != 'GARDEN')]
    extras = list(dict.fromkeys(extras))[:3]
    desc_seo = (f'{nombre} for sale in {donde}: {num(m2)} m²' + (f', {hab}' if hab else '')
                + (f', {mas(banos, "bathroom", "bathrooms")}' if banos else '') + (f', {", ".join(extras)}' if extras else '')
                + f'. {eur(precio)}. Viewings with Propitae.')
    vista = 'exterior' if x.get('vista') == 'EXTERIOR' else ('interior' if x.get('vista') == 'INTERIOR' else '')
    if not casa and 'GARDEN' in amen:
        amen = (amen - {'GARDEN'}) | {'SHARED_GARDEN'}
    cualidades = []
    if estado in ('As new', 'Renovated'): cualidades.append(estado.lower())
    if estado == 'New build': cualidades.append('new-build')
    if vista == 'exterior' and not casa: cualidades.append('exterior-facing')
    entrada = f'{" ".join([", ".join(cualidades)] if cualidades else [])} {nombre.lower()}'.strip()
    entrada = (entrada[:1].upper() + entrada[1:]) + f' of {num(m2)} m² in {sitio}'
    entrada += f', with {hab}' if hab else ''
    entrada += f' and {mas(banos, "bathroom", "bathrooms")}.' if banos else '.'
    con = [t for a_, t in (('TERRACE', 'terrace'), ('PRIVATE_GARDEN', 'garden'), ('PRIVATE_POOL', 'pool'),
                           ('PARKING_SPACE', 'parking'), ('STORAGE_ROOM', 'storage room'))
           if a_ in amen or (a_ == 'PRIVATE_GARDEN' and casa and 'GARDEN' in amen)]
    if con: entrada += ' With ' + (', '.join(con[:-1]) + ' and ' + con[-1] if len(con) > 1 else con[0]) + '.'
    planta = es.get('planta')
    p1 = []
    if planta:
        p1.append('On the ground floor.' if planta == 'Baja' else (f'On floor {planta.replace(".ª", "")}.' if planta.endswith('.ª') else f'Floor: {planta}.'))
    if vista == 'interior' and not casa: p1.append('It faces an inner courtyard: quiet, with no street noise.')
    ori = [ORIENTA[a] for a in (x.get('ori') or []) if a in ORIENTA]
    if ori: p1.append(f'{(" and ".join([", ".join(ori[:-1]), ori[-1]]) if len(ori) > 1 else ori[0]).capitalize()} facing.')
    if estado: p1.append({'As new': 'As new: move straight in.', 'New build': 'New build.',
                          'Renovated': 'Renovated: move straight in.', 'Good condition': 'In good condition.',
                          'Being renovated': 'Currently being renovated.',
                          'Needs renovation': 'Needs renovation: a chance to make it your own.'}[estado])
    p2 = []
    lista = [COMODIDAD.get(c, c) for c in (R.COMODIDAD[a_] for a_ in x.get('amen') or [] if a_ in R.COMODIDAD
                                            and a_ not in ('CLASSIC_BUILDING', 'ACCESSIBLE_HOUSING', 'PET_FRIENDLY', 'GARDEN'))]
    if 'SHARED_GARDEN' in amen: lista.append('Shared gardens')
    if 'GARDEN' in amen and casa: lista.append('Garden')
    lista = list(dict.fromkeys(lista))
    if lista: p2.append('Features: ' + (', '.join(l.lower() for l in lista[:-1]) + ' and ' + lista[-1].lower() if len(lista) > 1 else lista[0].lower()) + '.')
    cal = x.get('cal') or {}
    calef = ' '.join(v for v in (CALEFACCION.get(cal.get('heatingType') or ''), COMBUSTIBLE.get(cal.get('heatingFuel') or '')) if v)
    if calef: p2.append(f'{calef.capitalize()} heating.')
    if x.get('ano'):
        p2.append(f'Classic building from {x["ano"]}.' if 'CLASSIC_BUILDING' in amen and not casa and x['ano'] < 1960
                  else (f'Built in {x["ano"]}.' if casa else f'The building dates from {x["ano"]}.'))
    elif 'CLASSIC_BUILDING' in amen and not casa:
        p2.append('Classic building.')
    if 'ACCESSIBLE_HOUSING' in amen: p2.append('Step-free access.')
    if 'PET_FRIENDLY' in amen: p2.append('Pets allowed.')
    entrega = {'VACANT': 'It is vacant.', 'OWNER_OCCUPIED': 'The owner lives there now and it will be delivered vacant.',
               'RENTED': 'Sold with a tenant: a good fit for investors.'}.get(x.get('disp'), '')
    if estado == 'Being renovated': entrega = 'Delivered with the renovation finished.'
    p3 = [f'Located in {barrio}' + (f', {distrito} district' if distrito and distrito != barrio else '') + (f', {muni}.' if muni != barrio else '.')
          + (' ' + entrega if entrega else '')]
    if x.get('com') or x.get('ibi'):
        p3.append('Running costs: ' + ', '.join(v for v in (f'community fees €{num(x["com"])}/month' if x.get('com') else '',
                                                             f'property tax (IBI) €{num(x["ibi"])}/year' if x.get('ibi') else '') if v) + '.')
    rasgos = []
    for t, _ in es['rasgos']:
        if t == 'Ubicación':
            rasgos.append(['Location', f'{barrio}, {muni}.'])
        elif t in RASGOS:
            rasgos.append(list(RASGOS[t]))
    fotos = [[cod, f'{nombre} for sale in {barrio}: photo {k + 1}'] for k, (cod, _) in enumerate(es['fotos'])]
    return {
        'slug': es['slug'], 'tipo': nombre, 'titulo': titulo, 'titulo_remate': remate, 'titulo_seo': titulo_seo,
        'descripcion_seo': desc_seo, 'zona': es['zona'], 'nombre_bloque': f'The {nombre.lower()}',
        'entrada': entrada, 'descripcion': [' '.join(p) for p in (p1, p2, p3) if p], 'rasgos': rasgos[:6],
        'comodidades': [COMODIDAD.get(c, c) for c in es.get('comodidades', [])], 'conservacion': estado or None,
        'disponibilidad': disp or None, 'orientacion': ', '.join(o.capitalize() for o in ori) or None,
        'planta': ('Ground' if planta == 'Baja' else planta.replace('.ª', '')) if planta else None,
        'comunidad': f'€{num(x["com"])}/month' if x.get('com') else None, 'fotos': fotos,
    }


def ficha_propia(i):
    """Inmuebles propios: su bloque "en" manda; lo que falte se traduce de los datos."""
    en = dict(i.get('en') or {})
    en.setdefault('tipo', TIPOS.get(i['tipo'], i['tipo']))
    en.setdefault('titulo', f"{en['tipo']} for sale in {i['municipio']}")
    en.setdefault('titulo_remate', '')
    en.setdefault('titulo_seo', en['titulo'])
    en.setdefault('descripcion_seo', f"{en['tipo']} for sale in {i['municipio']}. {eur(i['precio'])}.")
    en.setdefault('zona', i['zona'])
    en.setdefault('nombre_bloque', f"The {en['tipo'].lower()}")
    if 'descripcion' not in en:
        en['entrada'] = 'Full description in Spanish below. Ask us and we will send it to you in English.'
        en['descripcion'] = [i['entrada']] + i['descripcion']
        en['sin_traducir'] = True
    en.setdefault('rasgos', [])
    en.setdefault('comodidades', [COMODIDAD.get(c, c) for c in i.get('comodidades', [])])
    en.setdefault('conservacion', ESTADO.get(i.get('conservacion') or '', i.get('conservacion')))
    en.setdefault('disponibilidad', LIBRE.get(i.get('disponibilidad') or '', i.get('disponibilidad')))
    en.setdefault('planta', 'Ground' if i.get('planta') == 'Baja' else i.get('planta'))
    en.setdefault('comunidad', i.get('comunidad'))
    if 'fotos' not in en:
        en['fotos'] = [[cod, f"{en['tipo']} for sale in {i['municipio']}: photo {k + 1}"] for k, (cod, _) in enumerate(i['fotos'])]
    en['slug'] = i['slug']
    return en


# ---------------------------------------------------------------- piezas de página
def cabeza(titulo, desc, url, imagen='/assets/img/compartir-puerta.png', robots='index, follow, max-image-preview:large', datos=()):
    h = G.cabeza(2, titulo, desc, url, imagen, robots, datos)
    h = h.replace('<html lang="es">', '<html lang="en">', 1).replace('content="es_ES"', 'content="en_US"', 1)
    h = h.replace('href="../../site.webmanifest"', 'href="/site.webmanifest"').replace('src="../../assets/js/site.js"', 'src="/assets/js/site.js"')
    h = h.replace(' title="Resumen para asistentes de IA"', ' title="Summary for AI assistants"')
    return h.replace('>Saltar al contenido</a>', '>Skip to content</a>', 1)


def pie(scripts=()):
    sc = ''.join(f'\n<script src="/{s}" defer></script>' for s in scripts)
    return __import__('marco').pie('en/x') + f'''
<a class="wa-float" href="{wa_url('Hello, I am writing from propitae.es and would like more information.')}" target="_blank" rel="noopener noreferrer" aria-label="Message us on WhatsApp">
{G.SVG_WA}
<span>WhatsApp</span>
</a>
<div class="aviso-cookies" role="region" aria-label="Cookie notice" hidden>
<p>This website <strong>does not use</strong> tracking or advertising cookies. <a href="/cookies/" hreflang="es">More information</a></p>
<button type="button" class="aviso-cookies-ok">OK</button>
</div>{sc}
</body>
</html>
'''


def migas_html(items):
    lis = ''.join(f'<li><a href="{u}">{E(n)}</a></li>' if u else f'<li aria-current="page">{E(n)}</li>' for n, u in items)
    return f'<nav class="breadcrumbs breadcrumbs--claro" aria-label="Breadcrumbs"><ol>{lis}</ol></nav>'


def pastillas(i):
    p = []
    if i.get('superficie'): p.append(f"{num(i['superficie'])} m²")
    if i.get('habitaciones'): p.append(mas(i['habitaciones'], 'bed', 'beds'))
    if i.get('banos'): p.append(mas(i['banos'], 'bath', 'baths'))
    if i.get('parcela'): p.append(f"Plot {num(i['parcela'])} m²")
    return p


def tarjeta(i, en, nivel=2, diferida=True):
    foto = i['fotos'][0]
    ruta = f"inmuebles/{i['slug']}/fotos/{foto[0]}-m.webp"
    ancho, alto = G.dimensiones(ruta)
    carga = ' loading="lazy"' if diferida else ''
    etiqueta = 'Exclusive' if i.get('exclusiva') and i['estado'] == 'En venta' else {'En venta': 'For sale', 'Reservado': 'Reserved', 'Vendido': 'Sold'}.get(i['estado'], i['estado'])
    return f'''<a class="inm-card rv" href="/en/properties/{i['slug']}/" data-cat="{G.slug(G.area(i["municipio"]))}">
<div class="foto"><img src="/{ruta}" alt="{E(en['fotos'][0][1])}" width="{ancho}" height="{alto}"{carga}><span class="tag">{E(etiqueta)}</span></div>
<div class="cuerpo"><span class="precio">{eur(i['precio'])}</span><h{nivel}>{E(en['titulo'])} {E(en.get('titulo_remate', ''))}</h{nivel}><span class="zona">{E(en['zona'])} · {E(i['municipio'])}</span>
<ul class="pastillas">{''.join(f'<li>{E(x)}</li>' for x in pastillas(i))}</ul></div>
</a>'''


def ficha(i, en, todos, ens):
    url = f"/en/properties/{i['slug']}/"
    fotos_es = f"/inmuebles/{i['slug']}/fotos/"
    carpeta = f"inmuebles/{i['slug']}/"
    msg = f"Hello, I am interested in the {en['tipo'].lower()} (ref. {i['ref']}) I saw on propitae.es. Could we arrange a viewing?"
    tabla = [('Price', eur(i['precio'])), ('Price per m²', f"€{num(round(i['precio'] / i['superficie']))}/m²" if i.get('superficie') else None),
             ('Built area', f"{num(i['superficie'])} m²" if i.get('superficie') else None),
             ('Usable area', f"{num(i['superficie_util'])} m²" if i.get('superficie_util') else None), ('Floor', en.get('planta')),
             ('Plot', f"{num(i['parcela'])} m²" if i.get('parcela') else None), ('Bedrooms', i.get('habitaciones')), ('Bathrooms', i.get('banos')),
             ('Year built', i.get('ano')), ('Condition', en.get('conservacion')), ('Energy rating', i.get('certificado')),
             ('Orientation', en.get('orientacion')), ('Property tax (IBI)', f"€{num(i['ibi_anual'])}/year" if i.get('ibi_anual') else None),
             ('Community fees', en.get('comunidad')), ('Availability', en.get('disponibilidad')), ('Reference', i['ref'])]
    filas = ''.join(f'<tr><th scope="row">{E(k)}</th><td>{E(v)}</td></tr>' for k, v in tabla if v)
    grandes = [(f'{fotos_es}{c}.webp', alt) for c, alt in en['fotos']]
    listado = json.dumps([[ruta, alt, *G.dimensiones(ruta.lstrip('/'))] for ruta, alt in grandes], ensure_ascii=False)
    botones = []
    for n, (codigo, alt) in enumerate(en['fotos'][:5]):
        mini = f'{fotos_es}{codigo}-m.webp'
        ruta = grandes[n][0] if n == 0 else mini
        ancho, alto = G.dimensiones(ruta.lstrip('/'))
        carga = ' fetchpriority="high"' if n == 0 else ' loading="lazy"'
        srcset = ''
        if n == 0:
            am, _ = G.dimensiones(mini.lstrip('/'))
            if am < ancho:
                srcset = f' srcset="{mini} {am}w, {ruta} {ancho}w" sizes="(max-width: 760px) 100vw, 650px"'
        extra = f'<span class="mas">See all {len(en["fotos"])} photos</span>' if n == 4 else ''
        nombre = f'See all {len(en["fotos"])} photos: {alt}' if extra else f'View photo: {alt}'
        botones.append(f'<button type="button" data-foto="{n}" aria-label="{E(nombre)}"><img src="{ruta}"{srcset} alt="{E(alt)}" width="{ancho}" height="{alto}"{carga}>{extra}</button>')
    otras = sorted((o for o in todos if o['slug'] != i['slug'] and o['estado'] != 'Vendido'),
                   key=lambda o: (o['municipio'] != i['municipio'], abs(o['precio'] - i['precio'])))
    schema = {'@context': 'https://schema.org', '@type': 'RealEstateListing', '@id': WEB + url + '#listing', 'url': WEB + url,
              'name': en['titulo_seo'], 'description': en['descripcion_seo'], 'datePosted': i['fecha'], 'inLanguage': 'en',
              'image': [f"{WEB}{r}" for r, _ in grandes[:8]],
              'offers': {'@type': 'Offer', 'price': i['precio'], 'priceCurrency': 'EUR',
                         'availability': 'https://schema.org/' + ('InStock' if i['estado'] == 'En venta' else 'SoldOut'),
                         'seller': {'@id': WEB + '/#organizacion'}}}
    robots = 'index, follow, max-image-preview:large' if i.get('indexar') else 'noindex, follow'
    mig = [('Home', '/en/'), ('Properties', '/en/properties/'), (en['titulo'], None)]
    h = cabeza(f"{en['titulo_seo']} | Propitae", en['descripcion_seo'], url, f"/inmuebles/{i['slug']}/compartir.jpg", robots, [schema])
    h += __import__('marco').cabecera(f"en/properties/{i['slug']}/index.html") + '\n'
    dosier = i.get('dossier') or f"/dossier/{i['slug']}-PROPITAE.pdf"
    aviso = '<p class="entrada" lang="en">Full description in Spanish. Ask us and we will send it to you in English.</p>' if en.get('sin_traducir') else ''
    cuerpo = (''.join(f'<p lang="es">{E(p)}</p>' for p in en['descripcion']) if en.get('sin_traducir')
              else f'<p class="entrada">{E(en["entrada"])}</p>' + ''.join(f'<p>{E(p)}</p>' for p in en['descripcion']))
    h += f'''<main id="contenido">
<div class="wrap">
<div class="ficha-cab">
<div>{migas_html(mig)}
<h1>{E(en['titulo'])} <span class="serif">{E(en.get('titulo_remate', ''))}</span></h1>
<p class="zona">{E(en['zona'])} · {E(i['municipio'])}, {'Madrid' if i['provincia'] in ('Madrid', 'Comunidad de Madrid') else E(i['provincia'])}, Spain</p></div>
<div class="precio">{eur(i['precio'])}<small>{'Exclusive · ' if i.get('exclusiva') else ''}Ref. {E(i['ref'])}</small></div>
</div>
<div class="galeria" data-galeria='{E(listado)}'>{''.join(botones)}</div>
<ul class="ficha-datos">
<li>{G.svg('m2')}<b>{num(i['superficie'])} m²</b> built</li>
{f"<li>{G.svg('parcela')}<b>{num(i['parcela'])} m²</b> plot</li>" if i.get('parcela') else ''}
{f"<li>{G.svg('hab')}<b>{i['habitaciones']}</b> {'bedroom' if i['habitaciones'] == 1 else 'bedrooms'}</li>" if i.get('habitaciones') else ''}
{f"<li>{G.svg('bano')}<b>{i['banos']}</b> {'bathroom' if i['banos'] == 1 else 'bathrooms'}</li>" if i.get('banos') else ''}
{f"<li>{G.svg('ano')}Built <b>{i['ano']}</b></li>" if i.get('ano') else ''}
</ul>
<div class="ficha-cuerpo">
<div>
<section class="ficha-bloque rv"><h2>{E(en['nombre_bloque'])}</h2>
{aviso}{cuerpo}
</section>
{f"""<section class="ficha-bloque rv"><h2>What makes it <span class="serif">special</span></h2>
<ul class="rasgos">{''.join(f'<li><b>{E(a)}</b><span>{E(b)}</span></li>' for a, b in en['rasgos'])}</ul>
</section>""" if en['rasgos'] else ''}
<section class="ficha-bloque rv"><h2>Key <span class="serif">facts</span></h2>
<table class="tabla-ficha"><tbody>{filas}</tbody></table>
<ul class="comodidades">{''.join(f'<li>{E(c)}</li>' for c in en.get('comodidades', []))}</ul>
</section>
{f"""<section class="ficha-bloque rv"><h2>{E(en.get('potencial_titulo') or 'Picture your life here')}</h2>
<ul class="rasgos">{''.join(f'<li><b>{E(a)}</b><span>{E(b)}</span></li>' for a, b in en['potencial'])}</ul>
</section>""" if en.get('potencial') else ''}
<section class="ficha-bloque rv"><h2>How we <span class="serif">work</span></h2>
<p>When there is an agreement, buyer and owner sit at the same table to talk about the property. The deposit goes straight to the owner's account, under a contract reviewed by Huspy's lawyers.</p>
<p>Buying from abroad? We can show you the property by video call and guide you through every step, from your NIE (Spanish tax ID) to the notary. Buyers pay no fee on the properties we list.</p>
</section>
</div>
<aside class="ficha-lateral" aria-label="Contact">
<div class="caja-contacto">
<span class="precio">{eur(i['precio'])}</span>
<p class="ref">{E(en['tipo'])} · Ref. {E(i['ref'])}</p>
<a class="btn btn-wa btn-bloque" href="{E(wa_url(msg))}" target="_blank" rel="noopener noreferrer">{G.SVG_WA.replace('width="26" height="26"', 'width="20" height="20"')}Book a viewing on WhatsApp</a>
<a class="btn btn-negro btn-bloque" href="tel:+{WA}">{G.svg('tel')}Call +34 665 288 919</a>
{f'<a class="btn btn-borde btn-bloque" href="{E(dosier)}" target="_blank" rel="noopener" hreflang="es">{G.svg("pdf")}Brochure (Spanish, PDF)</a>' if (G.RAIZ / dosier.lstrip('/')).exists() else ''}
<div class="asesores"><img src="/assets/img/wilson.webp" alt="" width="48" height="48" loading="lazy"><img src="/assets/img/alexandra.webp" alt="" width="48" height="48" loading="lazy"><span><b>Wilson and Alexandra</b><br>In person or by video call, whenever suits you.</span></div>
</div>
<div class="caja-financiar"><b>Need a mortgage?</b>A free study of your buying power and offers from several banks. <a href="/en/mortgage/">How we help</a></div>
</aside>
</div>
</div>
{f"""<section class="wrap otras"><h2 style="font-size:clamp(26px,2.6vw,34px);letter-spacing:-.02em;margin:0 0 24px">More properties</h2><div class="inm-lista">{''.join(tarjeta(o, ens[o['slug']], nivel=3) for o in otras[:3])}</div></section>""" if otras else ''}
<div class="visor" hidden role="dialog" aria-modal="true" aria-label="Property photos">
<div class="barra"><span data-cuenta></span><button type="button" data-cerrar aria-label="Close">✕</button></div>
<div class="escena"><button type="button" class="flecha ant" data-ant aria-label="Previous photo">‹</button><figure><figcaption></figcaption></figure><button type="button" class="flecha sig" data-sig aria-label="Next photo">›</button></div>
</div>
</main>
'''
    h += pie(['assets/js/inmueble.js?v=20261130'])
    G.escribir(f"en/properties/{i['slug']}/index.html", h)


def catalogo(datos):
    """datos: la lista que usa generar.catalogo() (propios + red), en el mismo orden."""
    red = {x['slug']: x for x in R.leer()}
    ens = {}
    for i in datos:
        ens[i['slug']] = ficha_red(red[i['slug']], i) if i.get('red') and i['slug'] in red else ficha_propia(i)
    visibles = [i for i in datos if i['estado'] != 'Vendido'] + [i for i in datos if i['estado'] == 'Vendido']
    for i in datos:
        ficha(i, ens[i['slug']], datos, ens)
    zonas = {}
    for i in visibles:
        if i['estado'] != 'Vendido': zonas[G.area(i['municipio'])] = zonas.get(G.area(i['municipio']), 0) + 1
    orden = sorted(zonas, key=lambda m: -zonas[m])
    chips = ('<ul class="chips" aria-label="Areas"><li><a href="#" data-filtro="" aria-current="true">All</a></li>'
             + ''.join(f'<li><a href="#" data-filtro="{G.slug(m)}">{E(AREAS.get(m, m))}</a></li>' for m in orden) + '</ul>') if len(orden) > 1 else ''
    total = sum(zonas.values())
    indexar = any(i.get('indexar') for i in datos)
    lista = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Propitae properties for sale',
             'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'url': f"{WEB}/en/properties/{i['slug']}/", 'name': ens[i['slug']]['titulo_seo']}
                                 for n, i in enumerate(x for x in visibles if x.get('indexar'))]}
    h = cabeza('Apartments and houses for sale in Madrid | Propitae',
               f'{total} apartments, penthouses and houses for sale in Madrid, with photos, key facts and prices. Viewings in person or by video call.',
               '/en/properties/', robots='index, follow, max-image-preview:large' if indexar else 'noindex, follow', datos=[lista])
    h += __import__('marco').cabecera('en/properties/index.html') + '\n'
    h += f'''<main id="contenido">
<section class="page-hero">
<div class="wrap">
<nav class="breadcrumbs" aria-label="Breadcrumbs"><ol><li><a href="/en/">Home</a></li><li aria-current="page">Properties</li></ol></nav>
<p class="eyebrow">Properties</p>
<h1>Homes for sale <span class="serif">in Madrid.</span></h1>
<p class="lead">Apartments and houses in Madrid and nearby, ours and from the Huspy network. We show them to you, in person or by video call, and stay with you until the notary.</p>
</div>
</section>
<section class="wrap seccion" style="display:flex;flex-direction:column;gap:32px">
{chips}
<div class="inm-lista" data-lista>{"".join(tarjeta(i, ens[i['slug']], diferida=n > 2) for n, i in enumerate(visibles))}</div>
</section>
<section class="wrap" style="padding-bottom:var(--p-seccion)">
<div class="cta-bloque" style="margin-top:0"><strong>Can't find what you're looking for?</strong><span>With our Personal Shopper service we search, visit and negotiate for you, even while you are abroad.</span>
<div style="display:flex;flex-wrap:wrap;gap:10px"><a class="btn btn-azul" href="/en/buy/">Find me a home</a><a class="btn btn-borde" style="border-color:var(--tinta)" href="/en/contact/">Contact us</a></div></div>
</section>
</main>
'''
    h += pie(['assets/js/filtro.js'] if chips else [])
    G.escribir('en/properties/index.html', h)
    return ens
