#!/usr/bin/env python3
"""Propitae · máquina de redes con los inmuebles de la red.

Lee inmuebles/red.json (la misma fuente que la web), elige el lote del día y saca,
de cada inmueble, todo lo que hace falta para publicarlo:

  carrusel/01..07.jpg   4:5 (1080×1350): portada, 5 fotos y cierre      → Instagram, Facebook, TikTok (fotos)
  video-adivinanza.mp4  9:16 (1080×1920), «¿Cuánto cuesta?»: tres precios, suspense y la respuesta → Reels, TikTok
  video.mp4             el recorrido: una foto grande cada vez y el texto debajo  → estados de WhatsApp, Reels
  (cada vídeo con su -portada.jpg; y en la carpeta del lote, cual-te-quedas.mp4: tres casas de la red
   de precio parecido en pantalla y «¿cuál te quedas?»)
  estado.jpg            9:16, la portada en vertical                     → estado de WhatsApp (si no va el vídeo)
  textos.md             textos de Instagram, Facebook, TikTok, estado y grupos
  substack.html         el artículo, listo para pegar

Uso:
  python3 tools/redes/redes.py lote SALIDA [--n 5]      elige los 5 siguientes y genera todo en SALIDA/lote-NN/
  python3 tools/redes/redes.py lote SALIDA --refs PT-MAD-01,PT-COS-01
  python3 tools/redes/redes.py lote SALIDA --n 20 --privado red-privado.json   por turnos, sin juntar compañeros
  python3 tools/redes/redes.py pieza foto|carrusel|recorrido|cual|adivinanza AAAA-MM-DD SALIDA [--ref PT-…]   la pieza de esa hora (la usa la acción «Vídeos del día»)
  python3 tools/redes/redes.py hecho SALIDA/lote-NN      apunta el lote como publicado (tools/redes/publicados.json)

Reglas: nunca calle ni número, ni ref de Huspy ni compañero. Lo vendido no se genera
(en redes se queda lo ya publicado, con «VENDIDO» a mano). Se da la vuelta completa
a la red antes de repetir; lo nuevo entra primero.
"""
import datetime, hashlib, html, json, pathlib, re, shutil, subprocess, sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / 'tools'))
import red  # noqa: E402

PUBLICADOS = AQUI / 'publicados.json'
PORTADAS = json.loads((AQUI / 'portadas.json').read_text()) if (AQUI / 'portadas.json').exists() else {}
WEB = 'propitae.es'
WHATSAPP = '665 288 919'
WA_LINK = 'https://wa.me/34665288919'
# En Facebook el enlace se pulsa: el mensaje ya dice qué casa es y de dónde viene (lo lee propitae-crm, src/conversaciones.js, llegaDe)
wa_fb = lambda ref: f'{WA_LINK}?text=Me%20interesa%20{ref}%20%28Facebook%29'
ESTADO_CORTO = {'Como nuevo': 'Como nuevo', 'Reformado': 'Reformado', 'Obra nueva': 'Obra nueva',
                'Buen estado': 'Buen estado', 'En reforma': 'Se entrega reformado', 'Para reformar': 'Para reformar'}


# ---------------------------------------------------------------- datos
def num(n):
    return f'{n:,.0f}'.replace(',', '.')


def sitio(f):
    """Barrio corto y municipio. Nunca calle."""
    barrio = (f.get('_barrio') or '').strip()
    if f['municipio'] == 'Madrid':
        corto = re.split(r'\s*-\s*', barrio)[0] if barrio and barrio != 'Madrid' else ''
        return (corto, 'Madrid') if corto else ('Madrid', '')
    return (f['municipio'], '')


def preparar():
    crudos = {x['ref']: x for x in red.leer()}
    out = []
    for f in red.fichas():
        if f['estado'] != 'En venta':
            continue
        x = crudos[f['ref']]
        f['_barrio'] = red.lugar(x)[0]
        b, m = sitio(f)
        f['lugar'] = b                       # «Malasaña» / «Tres Cantos»
        f['lugar_largo'] = f'{b}, {m}' if m else b
        f['url'] = f'https://{WEB}/inmuebles/{f["slug"]}/'
        f['url_corta'] = f'{WEB}/inmuebles'
        n = f['tipo']
        f['nombre'] = f'{n} en {b}'
        datos = []
        if f.get('habitaciones'): datos.append(f'{f["habitaciones"]} dorm.')
        if f.get('banos'): datos.append(f'{f["banos"]} baño{"s" if f["banos"] != 1 else ""}')
        if f.get('superficie'): datos.append(f'{num(f["superficie"])} m²')
        f['datos'] = datos
        f['datos_largos'] = [d.replace('dorm.', 'dormitorio' + ('s' if (f.get('habitaciones') or 0) != 1 else '')) for d in datos]
        f['puntos'] = [r[0] for r in f['rasgos'] if r[0] != 'Ubicación'][:4]
        f['estado_corto'] = ESTADO_CORTO.get(f.get('conservacion') or '', '')
        f['inquilino'] = 'inquilino' in (f.get('disponibilidad') or '')
        out.append(f)
    return out


def banda(p):
    return 0 if p < 250_000 else 1 if p < 600_000 else 2 if p < 1_200_000 else 3


def elegir(fichas, n, hechos, grupos=None):
    """Lo nuevo primero; dentro del lote, precios, zonas y tipos distintos.
    Con grupos (ref → compañero, del archivo privado): se va por turnos, un inmueble de cada compañero,
    para que nunca salgan seguidos ni juntos los de la misma persona."""
    pend = [f for f in fichas if f['ref'] not in hechos]
    if len(pend) < n:  # vuelta completa: empieza otra
        pend = pend + [f for f in sorted(fichas, key=lambda f: hechos.get(f['ref'], '')) if f not in pend]
    pend.sort(key=lambda f: f['fecha'] or '', reverse=True)
    if grupos:
        colas = {}
        for f in pend:
            colas.setdefault(grupos.get(f['ref'], f['ref']), []).append(f)
        orden, lote = list(colas.values()), []
        while len(lote) < n and any(orden):
            for c in orden:
                if c and len(lote) < n: lote.append(c.pop(0))
        return lote
    lote = []
    for estricto in (3, 2, 1, 0):
        for f in pend:
            if len(lote) == n: break
            if f in lote: continue
            choca = [g for g in lote if (estricto >= 1 and g['lugar'] == f['lugar'])
                     or (estricto >= 2 and banda(g['precio']) == banda(f['precio']))
                     or (estricto >= 3 and g['tipo'] == f['tipo'] and g['tipo'] != 'Piso')]
            if not choca: lote.append(f)
    return lote


# ---------------------------------------------------------------- qué casa toca
HECHO = AQUI / 'publicado-meta.json'
FLOJAS = set(json.loads((AQUI / 'fotos-flojas.json').read_text())['refs'])


def _azar(*x):
    """Un orden que parece al azar pero siempre es el mismo para los mismos datos."""
    return hashlib.md5('·'.join(map(str, x)).encode()).hexdigest()


def usos(hecho):
    """Lo publicado hasta ahora, de lo más antiguo a lo último: [(fecha y hora, tipo, [refs])]."""
    lista = []
    for k, v in hecho.items():
        if k == '_videos':
            for dia, piezas_ in v.items():
                for tipo, x in piezas_.items():
                    lista.append((max((y['fecha'] for y in x.values() if isinstance(y, dict) and 'fecha' in y), default=dia), tipo,
                                  x.get('refs') or [x['ref']]))
        elif not k.startswith('_'):
            lista.append((max(y['fecha'] for y in v.values()), 'carrusel', [k]))
    return sorted(lista, key=lambda u: u[0])


def casa_del_dia(tipo, fichas, hecho, fecha):
    """La casa que lleva más tiempo sin salir. Nunca del mismo tipo y barrio que las últimas seis piezas (los lofts de un mismo
    edificio salían cuatro días seguidos) y, si se puede, de otro precio que la anterior. Las de fotos flojas no van solas."""
    por = {f['ref']: f for f in fichas}
    historia, ultima = usos(hecho), {}
    for cuando, _, refs in historia:
        for r in refs: ultima[r] = cuando[:10]
    grupo = lambda f: (f['tipo'], f['lugar'])
    recientes = [por[r] for _, _, refs in historia[-6:] for r in refs if r in por]
    evitar, previa = {grupo(f) for f in recientes}, banda(int(recientes[-1]['precio'])) if recientes else None
    orden = sorted((f for f in fichas if not (tipo in ('foto', 'adivinanza') and f['ref'] in FLOJAS)),
                   key=lambda f: (grupo(f) in evitar, ultima.get(f['ref'], ''), banda(int(f['precio'])) == previa, _azar(fecha, f['ref'])))
    return orden


def trio(fichas, hecho, fecha, vuelta=0):
    """Tres casas de precio parecido (el 12 % como mucho) y barrios distintos, las que más tiempo llevan sin compararse."""
    ultima, hoy = {}, datetime.date.fromisoformat(fecha)
    for cuando, tipo, refs in usos(hecho):
        if tipo == 'cual':
            for r in refs: ultima[r] = cuando[:10]
    dias = lambda f: min(90, (hoy - datetime.date.fromisoformat(ultima[f['ref']])).days) if f['ref'] in ultima else 90
    aptas = [f for f in fichas if f['ref'] not in FLOJAS and len(f['fotos']) >= 3]
    mejores = []
    for base in aptas:
        p, casas = int(base['precio']), [base]
        for f in sorted(aptas, key=lambda f: (-dias(f), _azar(fecha, vuelta, f['ref']))):
            if len(casas) < 3 and p <= int(f['precio']) <= p * 1.12 and f['lugar'] not in {c['lugar'] for c in casas}: casas.append(f)
        if len(casas) == 3: mejores.append((-min(map(dias, casas)), -sum(map(dias, casas)), _azar(fecha, vuelta, base['ref']), casas))
    return min(mejores, key=lambda m: m[:3])[3] if mejores else None


# ---------------------------------------------------------------- textos
def linea_puntos(f):
    p = [x.lower() for x in f['puntos'][:2]]
    if not p: return ''
    return (' y '.join(p)).capitalize() + '.'


def textos(f):
    precio = f'{num(f["precio"])} €'
    cuerpo = [f'{f["nombre"]}', precio, '', ' · '.join(f['datos_largos'])]
    if linea_puntos(f): cuerpo.append(linea_puntos(f))
    extra = f['estado_corto']
    if f['inquilino']: extra = (extra + '. ' if extra else '') + 'Se vende con inquilino'
    elif f.get('disponibilidad', '').startswith('Libre'): extra = (extra + '. ' if extra else '') + 'Libre'
    if extra: cuerpo.append(extra + '.')
    tags = ['#' + re.sub(r'[^a-z0-9ñ]', '', red.slug(f['lugar']).replace('-', '')), '#inmobiliaria', '#viviendaenventa']
    tags.insert(0, '#pisosmadrid' if f['municipio'] == 'Madrid' else '#madrid')
    ref = f'Ref. {f["ref"]}'

    ig = '\n'.join(cuerpo + ['', '¿Quieres verlo? Escríbenos por WhatsApp al ' + WHATSAPP + '.',
                             'Más fotos y todos los datos en propitae.es (enlace en el perfil).', '', ref, '', ' '.join(tags)])
    fb = '\n'.join(cuerpo + ['', 'Más fotos y todos los datos:', f['url'], '',
                             '¿Quieres verlo? Escríbenos por WhatsApp: ' + wa_fb(f['ref']), '', ref])
    tt = '\n'.join([f'{f["nombre"]} · {precio}', ' · '.join(f['datos_largos']), '',
                    'Ficha completa en propitae.es. Escríbenos y te lo enseñamos.', '', ' '.join(tags + ['#casa', '#pisos'])])
    estado = f'{f["nombre"]} · {precio}\n{f["url"]}'
    grupo = '\n'.join([f'{f["nombre"]}. {precio}.', ' · '.join(f['datos_largos']) + '.',
                       *( [linea_puntos(f)] if linea_puntos(f) else []), '',
                       'Fotos y datos: ' + f['url'], 'Si te interesa, escríbeme y te lo enseño.'])
    return {'Instagram': ig, 'Facebook': fb, 'TikTok': tt, 'Estado de WhatsApp': estado, 'Grupos (WhatsApp y Facebook)': grupo}


def substack(f):
    e = html.escape
    p = [f'<h1>{e(f["nombre"])}. {num(f["precio"])} €</h1>',
         f'<p><em>{e(" · ".join(f["datos_largos"]))}</em></p>',
         f'<p>{e(f["entrada"])}</p>'] + [f'<p>{e(d)}</p>' for d in f['descripcion']]
    if f['rasgos']:
        p.append('<h3>Lo mejor</h3><ul>' + ''.join(f'<li><strong>{e(t)}.</strong> {e(d)}</li>' for t, d in f['rasgos']) + '</ul>')
    p.append(f'<p>Todas las fotos y los datos en la ficha: <a href="{f["url"]}">{e(f["url"])}</a></p>')
    p.append(f'<p>¿Quieres verlo? Escríbenos por WhatsApp: <a href="{WA_LINK}">{WHATSAPP}</a>.</p>')
    p.append(f'<p>Ref. {e(f["ref"])}</p>')
    return f'<!-- Título: {e(f["nombre"])}, {num(f["precio"])} € · Subtítulo: {e(" · ".join(f["datos_largos"]))} -->\n' + '\n'.join(p)


# ---------------------------------------------------------------- piezas
def piezas(f, carpeta):
    """Lista de diapositivas que pinta plantilla.html."""
    fotos = [str((RAIZ / 'inmuebles' / f['slug'] / 'fotos' / f'{c}.webp').resolve()) for c, _ in f['fotos']]
    while len(fotos) < 6: fotos.append(fotos[-1])
    # portada elegida a mano cuando la primera foto no es la mejor (portadas.json: {"PT-MAD-01": 3})
    elegida = PORTADAS.get(f['ref'])
    if elegida and 1 < elegida <= len(fotos):
        fotos.insert(0, fotos.pop(elegida - 1))
    base = {'nombre': f['nombre'], 'tipo': f['tipo'], 'lugar': f['lugar_largo'], 'precio': num(f['precio']) + ' €',
            'datos': f['datos'], 'puntos': f['puntos'], 'estado': f['estado_corto'], 'web': WEB, 'wa': WHATSAPP,
            'ref': f['ref'], 'inquilino': f['inquilino']}
    lista = []
    for formato, sufijo in (('c', 'carrusel/{:02d}.jpg'), ('v', 'video/{:02d}.jpg')):
        lista.append({**base, 'modo': 'portada', 'formato': formato, 'foto': fotos[0], 'salida': str(carpeta / sufijo.format(1))})
        for k in range(1, 6):
            lista.append({**base, 'modo': 'foto', 'formato': formato, 'foto': fotos[k], 'n': k + 1, 'total': 7,
                          'salida': str(carpeta / sufijo.format(k + 1))})
        lista.append({**base, 'modo': 'cierre', 'formato': formato, 'foto': fotos[0], 'salida': str(carpeta / sufijo.format(7))})
    return lista


# ---------------------------------------------------------------- vídeos
# Un vídeo por casa, rodado cuadro a cuadro con video.html (rodar.mjs). Las fotos no se estiran: dos ventanas a su
# tamaño real y los textos en medio. «paso» = segundos entre cambio y cambio de foto.


def _fotos(f):
    fotos = [str((RAIZ / 'inmuebles' / f['slug'] / 'fotos' / f'{c}.webp').resolve()) for c, _ in f['fotos']]
    elegida = PORTADAS.get(f['ref'])
    if elegida and 1 < elegida <= len(fotos):
        fotos.insert(0, fotos.pop(elegida - 1))
    return fotos


def _alternas(fotos, n, paso, desde=0):
    """n fotos repartidas en las dos ventanas: arriba, abajo, arriba… una cada «paso» segundos."""
    return [{'src': fotos[(desde + k) % len(fotos)], 'v': 'ab'[k % 2], 't0': 0 if k < 2 else (k - 1) * paso} for k in range(n)]


def _arriba(fotos, n, paso, desde=0):
    return [{'src': fotos[(desde + k) % len(fotos)], 'v': 'a', 't0': k * paso} for k in range(n)]


def _lee(*textos):
    """Segundos que un texto necesita en pantalla: uno para que entre y 0,3 por palabra (Wilson, 16/12: ni correr ni
    alargar; cada cambio, el tiempo justo). Entre 1,8 y 4,5."""
    n = sum(len(str(t).split()) for t in textos if t)
    return round(min(4.5, max(1.8, 1.0 + .3 * n)), 1)


def _seguidos(bloques, t=0):
    """Pone t0 y t1 a cada bloque, uno detrás de otro, según lo que se tarda en leerlo."""
    for b in bloques:
        d = b.pop('dura', None) or _lee(b.get('sobre'), b.get('grande'), b.get('texto'), b.get('bajo'), *(b.get('fichas') or []))
        b['t0'], b['t1'] = round(t, 1), round(t + d, 1); t += d
    return round(t, 1)


CIERRE = 3.2   # segundos del final con el WhatsApp


def _redondo(x):
    paso = 5000 if x < 400000 else 10000 if x < 1000000 else 50000
    return int(round(x / paso) * paso)


def rodajes(f, carpeta):
    """Tres vídeos distintos de la misma casa (Wilson, 16/12/2026): cambia el diseño y lo que cuentan, no solo el texto.
    Ritmo pausado: cada texto dura lo que se tarda en leerlo dos veces."""
    fotos = _fotos(f)
    precio, lugar = num(f['precio']) + ' €', f['lugar_largo']
    largos, puntos = f['datos_largos'], [p for p in f['puntos'] if p not in f['datos']]
    metros = next((d for d in largos if 'm²' in d), largos[0] if largos else f['tipo'])
    resto = [d for d in largos if d != metros]
    extra = puntos[0] if puntos else (f['estado_corto'] or f['tipo'])
    fin = {'foto': fotos[0], 'nombre': f['nombre'], 'precio': precio, 'datos': ' · '.join(largos), 'wa': WHATSAPP, 'web': WEB}
    caro = {'sobre': f['nombre'], 'grande': precio, 'clase': 'xl' if len(precio) <= 10 else '', 'cuenta': f['precio'], 'bajo': 'Sin comisión para el comprador'}
    out = []
    # 1 · la adivinanza (la que más comentarios pide): el primer cuadro ya trae la pregunta y los tres precios
    p = int(f['precio']); ops = sorted({_redondo(p * .82), p, _redondo(p * 1.2)})
    if len(ops) == 3:
        giro = sum(map(ord, f['ref'])) % 3; ops = ops[giro:] + ops[:giro]
        out.append({'tipo': 'adivinanza', 'salida': str(carpeta / 'video-adivinanza.mp4'), 'portada': 2.0, 'fotos': _arriba(fotos, 4, 2.6), 'cierre': 10.2, 'total': 10.2 + CIERRE, 'fin': fin,
                    'quiz': {'opciones': [num(o) + ' €' for o in ops], 'buena': ops.index(p), 't_op': [.3, .5, .7], 't_cuenta': 3.6, 't_res': 6.6},
                    'textos': [{'t0': 0, 't1': 6.6, 'grande': '¿Cuánto cuesta?', 'bajo': f'{f["nombre"]} · ' + ' · '.join(largos)},
                               {'t0': 6.6, 't1': 10.2, 'sobre': f['nombre'], 'grande': precio, 'clase': 'xl' if len(precio) <= 10 else '', 'bajo': '¿Has acertado? Cuéntalo en comentarios'}]})
    # 2 · el recorrido: una sola foto grande cada vez, con calma, y el texto debajo
    tx = [{'sobre': 'En venta · ' + lugar, 'grande': f['nombre'], 'clase': 'l', 'fichas': [precio], 'dura': 3.2},
          {'grande': metros, 'clase': 'xl', 'fichas': resto},
          {'sobre': 'Y además', 'grande': extra, 'clase': 'l' if len(extra) > 12 else '', 'fichas': puntos[1:4]},
          {**caro, 'dura': 3.4}]
    t = _seguidos(tx); n = max(3, round(t / 2.6))
    out.append({'tipo': 'recorrido', 'salida': str(carpeta / 'video.mp4'), 'portada': 2.0, 'fotos': _arriba(fotos, n, round(t / n, 2)), 'cierre': t, 'total': t + CIERRE, 'fin': fin, 'textos': tx})
    return out


def que_compras(fichas, dest, hecho=None, fecha='', vuelta=0):
    """«¿Cuál te quedas?»: tres casas de la red de precio parecido y barrios distintos, las tres en pantalla,
    y la pregunta «¿cuál te quedas?» para que comenten. Salen las que llevan más tiempo sin compararse (28/12/2026:
    antes el tope de precio daba nueve de cada trece días las mismas tres casas)."""
    casas = trio(fichas, hecho or {}, fecha or datetime.date.today().isoformat(), vuelta)
    if not casas: return None
    casas = sorted(casas, key=lambda x: int(x['precio']))
    fotos, filas = [], []
    for i, f in enumerate(casas):
        t0 = i * 3.0
        fotos.append({'src': _fotos(f)[0], 'v': f'f{i}', 't0': t0})   # una sola foto por casa, la mejor, y se queda
        m2 = next((d for d in f['datos'] if 'm²' in d), '')
        filas.append({'t0': t0, 'precio': num(f['precio']) + ' €', 'texto': ' · '.join(x for x in (f['lugar'], m2) if x)})
    t = 3 * 3.0 + .6
    # el título no lleva precio: cada casa enseña el suyo, el de verdad
    textos = [{'t0': 0, 't1': t, 'sobre': 'Tres casas en Madrid', 'grande': '¿Cuál te quedas?', 'clase': 'l'},
              {'t0': t, 't1': t + 3.6, 'sobre': '¿Cuál te quedas?', 'grande': 'Escribe 1, 2 o 3', 'clase': 'l', 'bajo': 'Te leemos en comentarios'}]
    fin = {'foto': _fotos(casas[0])[0], 'nombre': 'Las tres están en', 'precio': WEB, 'datos': 'Sin comisión para el comprador', 'wa': WHATSAPP, 'web': ''}
    return {'refs': [f['ref'] for f in casas], 'casas': [{'precio': x['precio'], 'texto': x['texto']} for x in filas], 'tipo': 'tres', 'salida': str(dest / 'cual-te-quedas.mp4'), 'portada': t - .6, 'fotos': fotos, 'filas': filas, 'cierre': t + 3.6, 'total': t + 3.6 + CIERRE, 'fin': fin, 'textos': textos}


# ---------------------------------------------------------------- el vídeo de cada hora
def _tags(f):
    t = ['#' + re.sub(r'[^a-z0-9ñ]', '', red.slug(f['lugar']).replace('-', '')), '#inmobiliaria', '#viviendaenventa']
    return ' '.join(['#pisosmadrid' if f['municipio'] == 'Madrid' else '#madrid'] + t)


VIDEOS_TIPOS = ('recorrido', 'cual', 'adivinanza')
MUSICAS = sorted(p.name for p in AQUI.glob('musica*.m4a'))


def musica_del_dia(hecho):
    """Una canción distinta en cada vídeo: se da la vuelta a todas antes de repetir."""
    return MUSICAS[(1 + sum(1 for _, tipo, _ in usos(hecho) if tipo in VIDEOS_TIPOS)) % len(MUSICAS)] if MUSICAS else None


def _json(dest, d):
    (dest / 'video.json').write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')


def consejo_del_dia(hecho):
    """El primer carrusel de consejos.json que aún no ha salido; None si ya han salido todos. Un consejo no se repite."""
    ya = {r for _, tipo, refs in usos(hecho) if tipo == 'consejo' for r in refs}
    return next((c for c in json.loads((AQUI / 'consejos.json').read_text()) if c['id'] not in ya), None)


def pieza_consejo(c, fecha, dest):
    """Las láminas de un consejo para quien vende y su portada en vertical, que es la historia."""
    (dest / 'carrusel').mkdir(exist_ok=True); (dest / 'video').mkdir(exist_ok=True)
    n = lambda x: x.get('n') or x.get('n_pie')
    total, trabajos = max(n(x) or 0 for x in c['laminas']), []
    for i, x in enumerate(c['laminas'], 1):
        pie = 'Desliza ›' if x.get('portada') else f'{n(x)} / {total}' if n(x) else WEB
        trabajos.append({**x, 'pie': pie, 'foto': str(AQUI / 'propitae-tinta.svg'), 'salida': str(dest / f'carrusel/{i:02d}.jpg')})
    historia = {**trabajos[0], 'alto': True, 'pie': WEB, 'salida': str(dest / 'video/01.jpg')}
    (dest / 'trabajos.json').write_text(json.dumps(trabajos + [historia], ensure_ascii=False), encoding='utf-8')
    subprocess.run(['node', str(AQUI / 'pintar.mjs'), str(dest / 'trabajos.json'), str(AQUI / 'consejo.html')], check=True)
    (dest / 'trabajos.json').unlink()
    _json(dest, {'tipo': 'consejo', 'fecha': fecha, 'ref': c['id'], 'fotos': [t['salida'] for t in trabajos], 'historia': historia['salida'],
                 'instagram': c['instagram'], 'facebook': re.sub(r'\n+#.*$', '', c['instagram'])})
    print('consejo', fecha, c['id'], len(trabajos), 'imágenes')


def pieza_del_dia(tipo, fecha, salida, hecho=None, ref=None):
    """Hace UNA pieza para ese día y deja video.json con los archivos y los textos.
    tipo: recorrido | cual | adivinanza (vídeos) · foto (una imagen) · carrusel (siete) · consejo (para quien vende;
    cuando no quedan consejos nuevos, ese hueco lo ocupa el carrusel de otra casa)."""
    fichas = sorted([f for f in preparar() if len(f['fotos']) >= 4], key=lambda f: f['ref'])
    if hecho is None: hecho = json.loads(HECHO.read_text()) if HECHO.exists() else {}
    dest = pathlib.Path(salida); dest.mkdir(parents=True, exist_ok=True)
    if tipo == 'consejo':
        c = next((x for x in json.loads((AQUI / 'consejos.json').read_text()) if x['id'] == ref), None) if ref else consejo_del_dia(hecho)
        if c: return pieza_consejo(c, fecha, dest)
    orden = [f for f in fichas if f['ref'] == ref] if ref else casa_del_dia(tipo, fichas, hecho, fecha)
    if tipo in ('foto', 'carrusel', 'consejo'):
        f = orden[0]; tx = textos(f)
        (dest / 'carrusel').mkdir(exist_ok=True); (dest / 'video').mkdir(exist_ok=True)
        todas = piezas(f, dest)
        # del vertical solo hace falta la portada: es la historia
        trabajos = [t for t in todas if (t['formato'] == 'c' and (tipo != 'foto' or t['modo'] == 'portada'))
                    or (t['formato'] == 'v' and t['modo'] == 'portada')]
        if tipo == 'foto': trabajos[0]['sola'] = True
        (dest / 'trabajos.json').write_text(json.dumps(trabajos, ensure_ascii=False), encoding='utf-8')
        subprocess.run(['node', str(AQUI / 'pintar.mjs'), str(dest / 'trabajos.json'), str(AQUI / 'plantilla.html')], check=True)
        (dest / 'trabajos.json').unlink()
        fotos = [t['salida'] for t in trabajos if t['formato'] == 'c']
        _json(dest, {'tipo': tipo, 'fecha': fecha, 'ref': f['ref'], 'fotos': fotos, 'historia': str(dest / 'video/01.jpg'),
                     'instagram': tx['Instagram'], 'facebook': tx['Facebook']})
        print(tipo, fecha, f['ref'], len(fotos), 'imágenes'); return
    refs = None
    if tipo == 'cual':
        r = que_compras(fichas, dest, hecho, fecha)
        if not r: raise SystemExit('No hay tres casas de precio parecido para «¿Cuál te quedas?»')
        lineas = [f'{i + 1} · {c["texto"]} · {c["precio"]}' for i, c in enumerate(r['casas'])]
        ig = '\n'.join(['Tres casas en Madrid. ¿Cuál te quedas?', 'Escribe 1, 2 o 3.', '', *lineas, '',
                        'Las tres están en propitae.es (enlace en el perfil).', '', '#pisosmadrid #inmobiliaria #viviendaenventa'])
        fb = '\n'.join(['Tres casas en Madrid. ¿Cuál te quedas?', 'Escribe 1, 2 o 3.', '', *lineas, '', 'Las tres están en https://propitae.es/inmuebles/'])
        ref, refs = 'tres', r['refs']
    else:
        for f in orden:   # la adivinanza no sale si los tres precios no son distintos: pasa a la siguiente
            r = next((x for x in rodajes(f, dest) if x['tipo'] == tipo), None)
            if r: break
        else:
            raise SystemExit('No hay casa para ' + tipo)
        tx, ref = textos(f), f['ref']
        if tipo == 'adivinanza':
            cab = ['¿Cuánto dirías que cuesta?', '', f['nombre'], ' · '.join(f['datos_largos']), '', 'La respuesta, en el vídeo. ¿Has acertado?']
            ig = '\n'.join(cab + ['', 'Más fotos y todos los datos en propitae.es (enlace en el perfil).', '', f'Ref. {ref}', '', _tags(f)])
            fb = '\n'.join(cab + ['', 'Más fotos y todos los datos:', f['url'], '', f'Ref. {ref}'])
        else:
            ig, fb = tx['Instagram'], tx['Facebook']
    r['musica'] = musica_del_dia(hecho)
    (dest / 'rodajes.json').write_text(json.dumps([r], ensure_ascii=False), encoding='utf-8')
    subprocess.run(['node', str(AQUI / 'rodar.mjs'), str(dest / 'rodajes.json'), str(AQUI / 'video.html')], check=True)
    (dest / 'rodajes.json').unlink()
    _json(dest, {'tipo': tipo, 'fecha': fecha, 'ref': ref, **({'refs': refs} if refs else {}), 'mp4': r['salida'], 'portada_s': r.get('portada', 1.5),
                 'musica': r['musica'], 'instagram': ig, 'facebook': fb, 'tiktok': ig})
    print(tipo, fecha, ref, r['salida'], r['musica'])


def lote(salida, n, refs=None, privado=None):
    fichas = preparar()
    grupos = None
    if privado:  # archivo privado (fuera del repositorio) con el teléfono del compañero de cada ref
        grupos = {x['ref']: x.get('tel_companero') or x['ref'] for x in json.loads(pathlib.Path(privado).read_text())}
    hechos = json.loads(PUBLICADOS.read_text()) if PUBLICADOS.exists() else {'lotes': [], 'refs': {}}
    if refs:
        elegidos = [f for r in refs for f in fichas if f['ref'] == r]
    else:
        elegidos = elegir(fichas, n, hechos['refs'], grupos)
    num_lote = len(hechos['lotes']) + 1
    dest = pathlib.Path(salida) / f'lote-{num_lote:02d}'
    if dest.exists(): shutil.rmtree(dest)
    trabajos, resumen, rodar = [], [], []
    for i, f in enumerate(elegidos, 1):
        c = dest / f'{i}-{f["ref"]}'
        (c / 'carrusel').mkdir(parents=True)
        (c / 'video').mkdir()
        trabajos += piezas(f, c)
        rodar += rodajes(f, c)
        tx = textos(f)
        (c / 'textos.md').write_text(f'# {f["nombre"]} · {num(f["precio"])} € · {f["ref"]}\n\nFicha: {f["url"]}\n\n'
                                     + '\n\n'.join(f'## {k}\n\n```\n{v}\n```' for k, v in tx.items()) + '\n', encoding='utf-8')
        (c / 'substack.html').write_text(substack(f), encoding='utf-8')
        resumen.append((i, f, c))
    (dest / 'trabajos.json').write_text(json.dumps(trabajos, ensure_ascii=False), encoding='utf-8')
    subprocess.run(['node', str(AQUI / 'pintar.mjs'), str(dest / 'trabajos.json'), str(AQUI / 'plantilla.html')], check=True)
    comparado = que_compras(fichas, dest, json.loads(HECHO.read_text()) if HECHO.exists() else {}, vuelta=num_lote)
    if comparado: rodar.append(comparado)
    (dest / 'rodajes.json').write_text(json.dumps(rodar, ensure_ascii=False), encoding='utf-8')
    subprocess.run(['node', str(AQUI / 'rodar.mjs'), str(dest / 'rodajes.json'), str(AQUI / 'video.html')], check=True)
    (dest / 'rodajes.json').unlink()
    for i, f, c in resumen:
        shutil.copy(c / 'video' / '01.jpg', c / 'estado.jpg')
        shutil.rmtree(c / 'video')
    (dest / 'trabajos.json').unlink()
    horas = ['08:00', '13:30', '17:30', '20:30', '22:00']
    (dest / 'LOTE.md').write_text(f'# Lote {num_lote:02d}\n\n' + '\n'.join(
        f'- {horas[i - 1] if i <= 5 else ""} · {f["nombre"]} · {num(f["precio"])} € · {f["ref"]} · {f["url"]}' for i, f, _ in resumen)
        + '\n', encoding='utf-8')
    (dest / '.refs').write_text(','.join(f['ref'] for _, f, _ in resumen))
    print(dest)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'lote':
        n = int(a[a.index('--n') + 1]) if '--n' in a else 5
        refs = a[a.index('--refs') + 1].split(',') if '--refs' in a else None
        privado = a[a.index('--privado') + 1] if '--privado' in a else None
        lote(a[1], n, refs, privado)
    elif a and a[0] == 'pieza':
        pieza_del_dia(a[1], a[2], a[3], ref=a[a.index('--ref') + 1] if '--ref' in a else None)
    elif a and a[0] == 'hecho':
        # hecho CARPETA_DEL_LOTE  → apunta sus refs como publicadas hoy
        refs = (pathlib.Path(a[1]) / '.refs').read_text().split(',')
        h = json.loads(PUBLICADOS.read_text()) if PUBLICADOS.exists() else {'lotes': [], 'refs': {}}
        hoy = datetime.date.today().isoformat()
        h['lotes'].append({'fecha': hoy, 'refs': refs})
        for r in refs: h['refs'][r] = hoy
        PUBLICADOS.write_text(json.dumps(h, ensure_ascii=False, indent=1) + '\n')
        print('apuntado', refs)
    else:
        print(__doc__)
