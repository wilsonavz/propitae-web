#!/usr/bin/env python3
"""Propitae · inmuebles de la red (compañeros de Huspy que nos dan su permiso).

Una sola fuente: inmuebles/red.json. Cada entrada es un inmueble con sus datos
tal y como salen de Huspy (sin propietario, sin número de portal, sin coordenadas).
Este módulo hace dos cosas, siempre solo con lo necesario:

  python3 tools/red.py fotos   → descarga las fotos que falten (hasta 20 por inmueble),
                                  las deja en webp ligero y crea la imagen para
                                  compartir; borra las carpetas de los que se quitan.
  red.fichas()                 → convierte cada entrada en la ficha completa que
                                  usa tools/generar.py (textos en español escritos
                                  a partir de los datos, nunca copiados del anuncio).

Para quitar un inmueble vendido: se borra su bloque de red.json (o "estado": "Vendido").
Para añadir uno: se añade su bloque. La acción de GitHub hace el resto.
"""
import io, json, pathlib, re, shutil, sys, unicodedata, urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DATOS = RAIZ / 'inmuebles/red.json'
CDN = 'https://doc-media-cdn.huspy.net/{}?size=LARGE'
N_FOTOS = 20  # las suficientes para que el dosier cuente la visita por estancias
MARCA = '.red'  # archivo que marca las carpetas que gestiona este módulo

# ---------------------------------------------------------------- vocabulario
TIPOS = {  # propertySubType → (nombre, artículo, pronombre, género)
    'FLAT': ('Piso', 'el', 'lo', 'm'), 'APARTMENT': ('Piso', 'el', 'lo', 'm'), 'DUPLEX': ('Dúplex', 'el', 'lo', 'm'),
    'PENTHOUSE': ('Ático', 'el', 'lo', 'm'), 'STUDIO': ('Estudio', 'el', 'lo', 'm'), 'LOFT': ('Loft', 'el', 'lo', 'm'),
    'GROUND_FLOOR': ('Bajo', 'el', 'lo', 'm'), 'TRIPLEX': ('Tríplex', 'el', 'lo', 'm'),
    'CHALET': ('Chalet', 'el', 'lo', 'm'), 'DETACHED_HOUSE': ('Chalet independiente', 'el', 'lo', 'm'),
    'VILLA': ('Chalet independiente', 'el', 'lo', 'm'), 'SEMI_DETACHED_HOUSE': ('Chalet pareado', 'el', 'lo', 'm'),
    'SEMI_DETACHED': ('Chalet pareado', 'el', 'lo', 'm'), 'TERRACED_HOUSE': ('Chalet adosado', 'el', 'lo', 'm'),
    'TOWNHOUSE': ('Chalet adosado', 'el', 'lo', 'm'), 'HOUSE': ('Casa', 'la', 'la', 'f'),
    'COUNTRY_HOUSE': ('Casa de campo', 'la', 'la', 'f'), 'RUSTIC_HOUSE': ('Casa rústica', 'la', 'la', 'f'),
}
PADRES = {'HOUSE': ('Casa', 'la', 'la', 'f'), 'APARTMENT': ('Piso', 'el', 'lo', 'm')}
CASAS = {'CHALET', 'DETACHED_HOUSE', 'VILLA', 'SEMI_DETACHED_HOUSE', 'SEMI_DETACHED', 'TERRACED_HOUSE', 'TOWNHOUSE',
         'HOUSE', 'COUNTRY_HOUSE', 'RUSTIC_HOUSE'}
ESTADO = {'NEW': 'Como nuevo', 'UNDER_REFORMATION': 'En reforma', 'REQUIRES_REFORMATION': 'Para reformar', 'NEW_BUILD': 'Obra nueva', 'NEW_CONSTRUCTION': 'Obra nueva', 'GOOD': 'Buen estado',
          'GOOD_CONDITION': 'Buen estado', 'RENOVATED': 'Reformado', 'REFURBISHED': 'Reformado',
          'TO_REFORM': 'Para reformar', 'NEEDS_RENOVATION': 'Para reformar', 'TO_RENOVATE': 'Para reformar',
          'NEEDS_REFURBISHMENT': 'Para reformar', 'SECOND_HAND': 'Buen estado', 'USED': 'Buen estado'}
LIBRE = {'OWNER_OCCUPIED': 'Se entrega libre', 'VACANT': 'Libre, para entrar a vivir', 'AVAILABLE': 'Libre, para entrar a vivir', 'IMMEDIATE': 'Libre, para entrar a vivir',
         'RENTED': 'Alquilado, con inquilino',
         'TENANTED': 'Alquilado, con inquilino', 'OCCUPIED_BY_TENANT': 'Alquilado, con inquilino'}
ORIENTA = {'NORTH': 'norte', 'SOUTH': 'sur', 'EAST': 'este', 'WEST': 'oeste', 'NORTH_EAST': 'noreste',
           'NORTH_WEST': 'noroeste', 'SOUTH_EAST': 'sureste', 'SOUTH_WEST': 'suroeste'}
COMODIDAD = {  # amenities → texto de la ficha
    'AIR_CONDITIONING': 'Aire acondicionado', 'ELEVATOR': 'Ascensor', 'TERRACE': 'Terraza', 'BALCONY': 'Balcón',
    'BUILT_IN_WARDROBES': 'Armarios empotrados', 'EQUIPPED_KITCHEN': 'Cocina equipada', 'STORAGE_ROOM': 'Trastero',
    'PARKING_SPACE': 'Plaza de garaje', 'PUBLIC_POOL': 'Piscina comunitaria', 'ACCESSIBLE_HOUSING': 'Accesible',
    'PET_FRIENDLY': 'Se admiten mascotas', 'MOUNTAIN_VIEW': 'Vistas a la sierra',
    'PARKING': 'Plaza de garaje', 'GARAGE': 'Plaza de garaje', 'PRIVATE_PARKING': 'Plaza de garaje',
    'SWIMMING_POOL': 'Piscina', 'SHARED_POOL': 'Piscina comunitaria', 'PRIVATE_POOL': 'Piscina privada',
    'COMMUNITY_POOL': 'Piscina comunitaria', 'GARDEN': 'Jardín', 'PRIVATE_GARDEN': 'Jardín privado',
    'SHARED_GARDEN': 'Zonas verdes comunitarias', 'COMMUNITY_GARDEN': 'Zonas verdes comunitarias',
    'SHARED_GYM': 'Gimnasio comunitario', 'GYM': 'Gimnasio', 'CONCIERGE': 'Conserjería', 'DOORMAN': 'Portero',
    'SECURITY': 'Seguridad', 'VIDEO_INTERCOM': 'Videoportero', 'ALARM': 'Alarma', 'FIREPLACE': 'Chimenea',
    'HEATING': 'Calefacción', 'CLASSIC_BUILDING': 'Edificio clásico', 'ACCESSIBLE': 'Accesible',
    'WHEELCHAIR_ACCESSIBLE': 'Accesible', 'PADEL_COURT': 'Pista de pádel', 'TENNIS_COURT': 'Pista de tenis',
    'CHILDREN_AREA': 'Zona infantil', 'PLAYGROUND': 'Zona infantil', 'LAUNDRY': 'Lavadero', 'PATIO': 'Patio',
    'ROOFTOP': 'Azotea', 'SOLARIUM': 'Solárium', 'LOFT_SPACE': 'Buhardilla', 'ATTIC': 'Buhardilla',
    'UNDERFLOOR_HEATING': 'Suelo radiante', 'SOLAR_PANELS': 'Placas solares', 'BARBECUE': 'Barbacoa',
}
CALEFACCION = {'CENTRALISED': 'central', 'AUTONOMOUS': 'individual', 'INDIVIDUAL': 'individual', 'CENTRAL': 'central', 'COMMUNITY': 'central'}
COMBUSTIBLE = {'NATURAL_GAS': 'de gas natural', 'GAS': 'de gas', 'ELECTRIC': 'eléctrica', 'ELECTRICITY': 'eléctrica',
               'HEAT_PUMP': 'por bomba de calor', 'AEROTHERMAL': 'por aerotermia', 'DIESEL': 'de gasóleo',
               'OIL': 'de gasóleo', 'PELLET': 'de pellets', 'SOLAR': 'solar'}
# rasgos que se destacan, por orden de interés: amenity → (título, explicación)
RASGOS = [
    ('TERRACE', 'Terraza', 'Un espacio al aire libre para comer fuera, leer o tomar el sol.'),
    ('PRIVATE_GARDEN', 'Jardín privado', 'Tu propio espacio verde, sin salir de casa.'),
    ('GARDEN', 'Jardín', 'Verde y aire libre sin salir de casa.'),
    ('PRIVATE_POOL', 'Piscina privada', 'Los veranos de Madrid, en casa.'),
    ('SHARED_POOL', 'Piscina comunitaria', 'Para los veranos, sin el mantenimiento de una propia.'),
    ('SWIMMING_POOL', 'Piscina', 'Para los veranos de Madrid.'),
    ('COMMUNITY_POOL', 'Piscina comunitaria', 'Para los veranos, sin el mantenimiento de una propia.'),
    ('PARKING_SPACE', 'Plaza de garaje', 'Aparcar deja de ser un problema.'),
    ('PUBLIC_POOL', 'Piscina comunitaria', 'Para los veranos, sin el mantenimiento de una propia.'),
    ('PARKING', 'Plaza de garaje', 'Aparcar deja de ser un problema.'),
    ('GARAGE', 'Plaza de garaje', 'Aparcar deja de ser un problema.'),
    ('ELEVATOR', 'Ascensor', 'Cómodo para la compra, los carritos y los años que vienen.'),
    ('STORAGE_ROOM', 'Trastero', 'Sitio para la bici, las maletas y lo de temporada.'),
    ('AIR_CONDITIONING', 'Aire acondicionado', 'Fresco en verano sin obras ni gastos extra.'),
    ('SHARED_GYM', 'Gimnasio en el edificio', 'Entrenar sin salir de casa.'),
    ('DOORMAN', 'Portero', 'Más tranquilidad y alguien que recoge tus paquetes.'),
    ('CONCIERGE', 'Portero', 'Más tranquilidad y alguien que recoge tus paquetes.'),
    ('BALCONY', 'Balcón', 'Luz y aire en cada estación.'),
    ('BUILT_IN_WARDROBES', 'Armarios empotrados', 'Orden sin restar metros.'),
    ('EQUIPPED_KITCHEN', 'Cocina equipada', 'Lista para cocinar desde el primer día.'),
    ('CLASSIC_BUILDING', 'Edificio clásico', 'El encanto de los edificios de siempre.'),
    ('MOUNTAIN_VIEW', 'Vistas a la sierra', 'Horizonte abierto desde casa.'),
    ('PET_FRIENDLY', 'Con mascotas', 'Tu perro o tu gato, bienvenidos.'),
]
DESCARTE = re.compile(r'nuda propiedad|okupa|ocupad[oa] ilegal|no recibe visitas|sin visitas|cambio de uso', re.I)


def slug(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def num(n):
    return f'{n:,.0f}'.replace(',', '.')


def leer():
    if not DATOS.exists():
        return []
    return json.loads(DATOS.read_text(encoding='utf-8'))['inmuebles']


# ---------------------------------------------------------------- lugar
REGIONES = {'Corredor del Henares', 'Zona norte', 'Zona noroeste', 'Zona sur', 'Zona suroeste', 'Zona sureste',
            'Zona este', 'Zona oeste', 'Sierra Norte', 'Sierra Oeste', 'Sierra de Guadarrama', 'Las Vegas'}
ABREVIATURAS = [(r'^C\.\s*', 'Calle '), (r'^Corre\.\s*', 'Corredera '), (r'\bSta\.\s*', 'Santa '), (r'\bSto\.\s*', 'Santo '),
                (r'\bGral\.\s*', 'General '), (r'^Avda\.?\s*', 'Avenida '), (r'^Pza\.?\s*', 'Plaza '), (r'^P\.º\s*', 'Paseo ')]


def lugar(x):
    """«Barrio, Distrito, Madrid capital» o «Barrio, Municipio, Zona norte» → (barrio, distrito, municipio)."""
    partes = [p.strip() for p in (x.get('zona') or '').split(',') if p.strip()]
    if partes and partes[-1] in REGIONES:
        partes = partes[:-1]
    muni = re.sub(r'\s*capital$', '', partes[-1]) if partes else 'Madrid'
    distrito = ''
    if len(partes) >= 3:
        distrito = re.sub(r'^Madrid capital\s*', '', partes[-2]).strip()
    barrio = (x.get('barrio') or '').strip()
    if not barrio or barrio in REGIONES or barrio == muni or barrio == partes[-1]:
        barrio = muni
    return barrio, distrito if distrito != barrio else '', muni


def calle_publica(x):
    """En red.json solo se guarda la calle que el compañero ya enseña en su anuncio, y nunca el número."""
    c = (x.get('calle') or '').strip()
    for a, b in ABREVIATURAS:
        c = re.sub(a, b, c)
    return re.sub(r'\s*,?\s*\d.*$', '', c).strip()


# ---------------------------------------------------------------- ficha
def tipo(x):
    if x.get('tipo') in ('APARTMENT', 'FLAT') and not x.get('dorm'):
        return ('Estudio', 'el', 'lo', 'm')
    return TIPOS.get(x.get('tipo')) or PADRES.get(x.get('padre')) or ('Vivienda', 'la', 'la', 'f')


def ficha(x, n):
    nombre, art, pron, gen = tipo(x)
    barrio, distrito, muni = lugar(x)
    calle = calle_publica(x)
    casa = x.get('tipo') in CASAS or x.get('padre') == 'HOUSE'
    dorm, banos, m2, precio = x.get('dorm') or 0, x.get('banos') or 0, x.get('m2') or 0, x['precio']
    amen = set(x.get('amen') or [])
    o = 'a' if gen == 'f' else 'o'
    sitio = barrio if barrio == muni else f'{barrio}, {muni}'
    hab = f'{dorm} dormitorio{"s" if dorm != 1 else ""}' if dorm else ''
    titulo = f'{nombre} en venta en {barrio}'
    remate = f'con {hab}' if hab else (f'de {num(m2)} m²' if m2 else '')
    donde = f'{calle}, {sitio}' if calle else sitio
    titulo_seo = f'{nombre}{" de " + hab if hab else ""} en venta en {donde}'
    # descripción para buscadores: corta, con los datos que se buscan
    extras = [COMODIDAD[a].lower() for a in ('TERRACE', 'PRIVATE_POOL', 'PRIVATE_GARDEN', 'GARDEN', 'PARKING_SPACE', 'PUBLIC_POOL', 'ELEVATOR', 'STORAGE_ROOM') if a in amen and (casa or a != 'GARDEN')]
    extras = list(dict.fromkeys(extras))[:3]
    desc_seo = (f'{nombre} en venta en {donde}: {num(m2)} m²'
                + (f', {hab}' if hab else '') + (f', {banos} baño{"s" if banos != 1 else ""}' if banos else '')
                + (f', {", ".join(extras)}' if extras else '') + f'. {num(precio)} €. Visita con Propitae.')
    estado = ESTADO.get(x.get('cond') or '', '')
    disp = LIBRE.get(x.get('disp') or '', '')
    planta = x.get('planta')
    planta_txt = None
    if planta not in (None, ''):
        planta_txt = 'Baja' if str(planta) in ('0', 'BAJA', 'GROUND') else (f'{planta}.ª' if str(planta).lstrip('-').isdigit() else str(planta).capitalize())
    ori = [ORIENTA[a] for a in (x.get('ori') or []) if a in ORIENTA]
    cal = x.get('cal') or {}
    calef = ' '.join(v for v in (CALEFACCION.get(cal.get('heatingType') or ''), COMBUSTIBLE.get(cal.get('heatingFuel') or '')) if v)
    ener = x.get('ener') if isinstance(x.get('ener'), str) else (x.get('ener') or {}).get('energyConsumptionType')
    vista = 'exterior' if x.get('vista') == 'EXTERIOR' else ('interior' if x.get('vista') == 'INTERIOR' else '')

    # entrada: una frase que resume (sin repetirla luego)
    if not casa and 'GARDEN' in amen:
        amen = (amen - {'GARDEN'}) | {'SHARED_GARDEN'}
    cualidades = []
    if vista == 'exterior' and not casa: cualidades.append('exterior')
    if estado in ('Como nuevo', 'Reformado'): cualidades.append(estado.lower().replace('nuevo', f'nuev{o}').replace('reformado', f'reformad{o}'))
    if estado == 'Obra nueva': cualidades.append('de obra nueva')
    entrada = f'{nombre}{" " + " y ".join(cualidades) if cualidades else ""} de {num(m2)} m² en {sitio}'
    entrada += f', con {hab}' if hab else ''
    entrada += f' y {banos} baño{"s" if banos != 1 else ""}.' if banos else '.'
    con = [t for a_, t in (('TERRACE', 'terraza'), ('PRIVATE_GARDEN', 'jardín'), ('PRIVATE_POOL', 'piscina'),
                           ('PARKING_SPACE', 'garaje'), ('STORAGE_ROOM', 'trastero')) if a_ in amen or (a_ == 'PRIVATE_GARDEN' and casa and 'GARDEN' in amen)]
    if con: entrada += ' Con ' + (', '.join(con[:-1]) + ' y ' + con[-1] if len(con) > 1 else con[0]) + '.'

    # cuerpo
    p1 = []
    if planta_txt: p1.append(f'Está en {"planta baja" if planta_txt == "Baja" else "la planta " + planta_txt}.')
    if vista == 'interior' and not casa: p1.append('Da a un patio interior: tranquilo y sin ruido de calle.')
    if ori: p1.append(f'Orientación {" y ".join([", ".join(ori[:-1]), ori[-1]] if len(ori) > 1 else ori)}.')
    if estado: p1.append({'Como nuevo': f'Está como nuev{o}: para entrar sin obras.', 'Obra nueva': 'Es obra nueva.',
                          'Reformado': f'Está reformad{o}: para entrar sin obras.', 'Buen estado': 'Está en buen estado.',
                          'En reforma': 'Ahora mismo está en reforma.',
                          'Para reformar': f'Necesita reforma: una oportunidad para dejarl{"a" if gen == "f" else "o"} a tu gusto.'}[estado])
    p2 = []
    lista = [COMODIDAD[a_] for a_ in x.get('amen') or [] if a_ in COMODIDAD and a_ not in ('CLASSIC_BUILDING', 'ACCESSIBLE_HOUSING', 'PET_FRIENDLY', 'GARDEN')]
    if 'SHARED_GARDEN' in amen: lista.append('Zonas verdes comunitarias')
    if 'GARDEN' in amen and casa: lista.append('Jardín')
    lista = list(dict.fromkeys(lista))
    if lista: p2.append('Cuenta con ' + (', '.join(l.lower() for l in lista[:-1]) + ' y ' + lista[-1].lower() if len(lista) > 1 else lista[0].lower()) + '.')
    if calef: p2.append(f'Calefacción {calef}.')
    if x.get('ano'):
        p2.append(f'Edificio clásico de {x["ano"]}.' if 'CLASSIC_BUILDING' in amen and not casa and x['ano'] < 1960 else (f'Se construyó en {x["ano"]}.' if casa else f'El edificio es de {x["ano"]}.'))
    elif 'CLASSIC_BUILDING' in amen and not casa:
        p2.append('Edificio clásico.')
    if 'ACCESSIBLE_HOUSING' in amen: p2.append('Acceso adaptado.')
    if 'PET_FRIENDLY' in amen: p2.append('Se admiten mascotas.')
    entrega = {'VACANT': 'Está libre.', 'OWNER_OCCUPIED': 'Ahora vive el propietario y se entrega libre.',
               'RENTED': 'Se vende con inquilino: interesante para inversores.'}.get(x.get('disp'), '')
    if estado == 'En reforma': entrega = 'Se entrega con la reforma terminada.'
    p3 = [f'Está en {barrio}' + (f', en el distrito de {distrito}' if distrito and distrito != barrio else '') + (f', {muni}.' if muni != barrio else '.')
          + (' ' + entrega if entrega else '')]
    if x.get('com') or x.get('ibi'):
        p3.append('Gastos: ' + ', '.join(v for v in (f'comunidad {num(x["com"])} €/mes' if x.get('com') else '', f'IBI {num(x["ibi"])} €/año' if x.get('ibi') else '') if v) + '.')
    descripcion = [' '.join(p) for p in (p1, p2, p3) if p]

    rasgos = []
    vistos = set()
    for a, t, e in RASGOS:
        if a in amen and t not in vistos:
            rasgos.append([t, e]); vistos.add(t)
    if 'SHARED_GARDEN' in amen and 'Jardín' not in vistos: rasgos.insert(0, ['Zonas verdes', 'Jardines comunitarios para pasear o jugar.'])
    if vista == 'exterior' and not casa: rasgos.append(['Exterior', 'Luz natural y vistas a la calle.'])
    if estado in ('Como nuevo', 'Reformado', 'Obra nueva'): rasgos.append(['Para entrar a vivir', 'Sin obras ni sorpresas.'])
    if estado == 'Para reformar': rasgos.append(['A tu gusto', 'Una reforma para dejarl' + ('a' if gen == 'f' else 'o') + ' como quieras.'])
    rasgos.append(['Ubicación', f'{barrio}, {muni}.'])
    rasgos = rasgos[:6]

    pies = x.get('pies') or []  # qué estancia es cada foto (lo usa el dosier para contar la visita)
    fotos = [[f'{k + 1:02d}', pies[k] if k < len(pies) and pies[k] else f'{nombre} en venta en {barrio}: foto {k + 1}']
             for k in range(min(N_FOTOS, len(x.get('fotos') or [])))]
    return {
        'slug': x['slug'], 'indexar': x.get('indexar', True), 'estado': x.get('estado', 'En venta'),
        'exclusiva': 'EXCLUSIVE' in (x.get('tags') or []), 'ref': x['ref'], 'tipo': nombre,
        'tipo_schema': 'SingleFamilyResidence' if casa else 'Apartment', 'operacion': 'venta',
        'articulo': art, 'pronombre': pron, 'nombre_bloque': f'{art.capitalize()} {nombre.lower()}',
        'titulo': titulo, 'titulo_remate': remate, 'titulo_seo': titulo_seo, 'descripcion_seo': desc_seo,
        'zona': barrio if not calle else f'{calle}, {barrio}', 'municipio': muni, 'provincia': 'Comunidad de Madrid',
        'precio': precio, 'superficie': m2, 'habitaciones': dorm or None, 'banos': banos or None,
        'planta': planta_txt, 'ano': x.get('ano'), 'conservacion': estado or None,
        'certificado': ener if ener and ener not in ('NOT_AVAILABLE', 'IN_PROCESS', 'EXEMPT') else None,
        'orientacion': ', '.join(o_.capitalize() for o_ in ori) or None, 'ibi_anual': x.get('ibi'),
        'comunidad': f'{num(x["com"])} €/mes' if x.get('com') else None, 'disponibilidad': ('Al terminar la reforma' if estado == 'En reforma' else disp) or None,
        'fecha': (x.get('alta') or '')[:10] or x.get('fecha'), 'entrada': entrada, 'descripcion': descripcion,
        'rasgos': rasgos, 'comodidades': list(dict.fromkeys(COMODIDAD[a] for a in x.get('amen') or [] if a in COMODIDAD)),
        'fotos': fotos, 'filtro': muni, 'red': True,
    }


def fichas():
    """Las fichas listas para generar.py. Se saltan las que aún no tienen fotos en el repositorio."""
    salida = []
    for n, x in enumerate(leer()):
        f = ficha(x, n)
        carpeta = RAIZ / 'inmuebles' / f['slug'] / 'fotos'
        f['fotos'] = [p for p in f['fotos'] if (carpeta / f'{p[0]}.webp').exists()]
        if len(f['fotos']) < 1:
            print(f'  (sin fotos todavía) {f["slug"]}', file=sys.stderr)
            continue
        salida.append(f)
    return salida


# ---------------------------------------------------------------- fotos
def bajar(url):
    pet = urllib.request.Request(url, headers={'User-Agent': 'propitae-web/1.0'})
    with urllib.request.urlopen(pet, timeout=60) as r:
        return r.read()


def fotos():
    from PIL import Image, ImageOps
    datos = leer()
    vivos = {x['slug'] for x in datos if x.get('estado', 'En venta') != 'Vendido'}
    # 1. borrar carpetas de inmuebles de la red que ya no están (vendidos o quitados)
    for marca in (RAIZ / 'inmuebles').glob(f'*/{MARCA}'):
        if marca.parent.name not in vivos:
            shutil.rmtree(marca.parent)
            print('quitado', marca.parent.name)
    # 2. bajar las que falten
    nuevas = 0
    for x in datos:
        if x['slug'] not in vivos:
            continue
        base = RAIZ / 'inmuebles' / x['slug']
        (base / 'fotos').mkdir(parents=True, exist_ok=True)
        (base / MARCA).write_text('Carpeta generada por tools/red.py desde inmuebles/red.json\n', encoding='utf-8')
        for k, codigo in enumerate((x.get('fotos') or [])[:N_FOTOS]):
            destino = base / 'fotos' / f'{k + 1:02d}.webp'
            if destino.exists():
                continue
            try:
                im = Image.open(io.BytesIO(bajar(CDN.format(codigo))))
            except Exception as e:  # una foto que falla no para el resto
                print('  foto no disponible', x['slug'], codigo, e)
                continue
            im = ImageOps.exif_transpose(im).convert('RGB')
            grande = im.copy(); grande.thumbnail((1280, 1280)); grande.save(destino, 'WEBP', quality=68, method=6)
            mini = im.copy(); mini.thumbnail((640, 640)); mini.save(base / 'fotos' / f'{k + 1:02d}-m.webp', 'WEBP', quality=64, method=6)
            if k == 0:
                ImageOps.fit(im, (1200, 630)).save(base / 'compartir.jpg', 'JPEG', quality=78, optimize=True, progressive=True)
            nuevas += 1
    print(f'Fotos: {nuevas} nuevas, {len(vivos)} inmuebles de la red')


if __name__ == '__main__':
    if sys.argv[1:] == ['fotos']:
        fotos()
    else:
        print(__doc__)
