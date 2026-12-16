#!/usr/bin/env python3
"""Propitae · máquina de redes con los inmuebles de la red.

Lee inmuebles/red.json (la misma fuente que la web), elige el lote del día y saca,
de cada inmueble, todo lo que hace falta para publicarlo:

  carrusel/01..07.jpg   4:5 (1080×1350): portada, 5 fotos y cierre      → Instagram, Facebook, TikTok (fotos)
  video.mp4             9:16 (1080×1920), el recorrido, unos 18 s          → Reels, TikTok, estados de WhatsApp
  video-historia.mp4    la historia: una frase cada vez, con los textos de la ficha
  video-adivinanza.mp4  «¿Cuánto cuesta?»: tres precios, cuenta atrás y la respuesta
  (y en la carpeta del lote, que-compras.mp4: tres casas de la red de precio parecido)
  estado.jpg            9:16, la portada en vertical                     → estado de WhatsApp (si no va el vídeo)
  textos.md             textos de Instagram, Facebook, TikTok, estado y grupos
  substack.html         el artículo, listo para pegar

Uso:
  python3 tools/redes/redes.py lote SALIDA [--n 5]      elige los 5 siguientes y genera todo en SALIDA/lote-NN/
  python3 tools/redes/redes.py lote SALIDA --refs PT-MAD-01,PT-COS-01
  python3 tools/redes/redes.py lote SALIDA --n 20 --privado red-privado.json   por turnos, sin juntar compañeros
  python3 tools/redes/redes.py hecho SALIDA/lote-NN      apunta el lote como publicado (tools/redes/publicados.json)

Reglas: nunca calle ni número, ni ref de Huspy ni compañero. Lo vendido no se genera
(en redes se queda lo ya publicado, con «VENDIDO» a mano). Se da la vuelta completa
a la red antes de repetir; lo nuevo entra primero.
"""
import datetime, html, json, pathlib, re, shutil, subprocess, sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / 'tools'))
import red  # noqa: E402

PUBLICADOS = AQUI / 'publicados.json'
PORTADAS = json.loads((AQUI / 'portadas.json').read_text()) if (AQUI / 'portadas.json').exists() else {}
WEB = 'propitae.es'
WHATSAPP = '665 288 919'
WA_LINK = 'https://wa.me/34665288919'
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
    tags.insert(0, '#pisosmadrid' if f['municipio'] == 'Madrid' else '#comunidaddemadrid')
    ref = f'Ref. {f["ref"]}'

    ig = '\n'.join(cuerpo + ['', '¿Quieres verlo? Escríbenos por WhatsApp al ' + WHATSAPP + '.',
                             'Más fotos y todos los datos en propitae.es (enlace en el perfil).', '', ref, '', ' '.join(tags)])
    fb = '\n'.join(cuerpo + ['', 'Más fotos y todos los datos:', f['url'], '',
                             '¿Quieres verlo? Escríbenos por WhatsApp: ' + WA_LINK, '', ref])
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
    # 1 · el recorrido: dos ventanas de fotos, nombre, metros, lo mejor y el precio
    tx = [{'sobre': 'En venta · ' + lugar, 'grande': f['nombre'], 'clase': 'l'},
          {'grande': metros, 'clase': 'xl', 'fichas': resto},
          {'sobre': 'Y además', 'grande': extra, 'clase': 'l' if len(extra) > 12 else '', 'fichas': puntos[1:4]},
          {**caro, 'dura': 3.4}]
    t = _seguidos(tx)
    out.append({'tipo': 'recorrido', 'salida': str(carpeta / 'video.mp4'), 'fotos': _alternas(fotos, 8, round(t / 7.4, 2)), 'cierre': t, 'total': t + CIERRE, 'fin': fin, 'textos': tx})
    # 2 · la historia: una foto grande y una frase cada vez, con los textos de la ficha de la web
    rasgos = [r for r in f['rasgos'] if r[0] != 'Ubicación' and len(r[1]) <= 90][:2]
    if rasgos:
        rel = [{'sobre': lugar, 'texto': f'{f["nombre"]}, por dentro.'}] + [{'sobre': a, 'texto': b} for a, b in rasgos]
        rel.append({'sobre': f['nombre'], 'texto': precio, 'clase': 'p', 'bajo': ' · '.join(largos), 'dura': 3.2})
        t = _seguidos(rel); n = max(3, round(t / 2.4))
        out.append({'tipo': 'historia', 'salida': str(carpeta / 'video-historia.mp4'), 'fotos': _arriba(fotos, n, round(t / n, 2), 1),
                    'cierre': t, 'total': t + CIERRE, 'fin': fin, 'textos': [], 'relato': rel})
    # 3 · la adivinanza: tres precios, cuenta atrás de 3 segundos y la respuesta
    p = int(f['precio']); ops = sorted({_redondo(p * .82), p, _redondo(p * 1.2)})
    if len(ops) == 3:
        giro = sum(map(ord, f['ref'])) % 3; ops = ops[giro:] + ops[:giro]
        out.append({'tipo': 'adivinanza', 'salida': str(carpeta / 'video-adivinanza.mp4'), 'fotos': _arriba(fotos, 6, 1.8, 2), 'cierre': 9.6, 'total': 9.6 + CIERRE, 'fin': fin,
                    'quiz': {'opciones': [num(o) + ' €' for o in ops], 'buena': ops.index(p), 't_op': [1.0, 1.5, 2.0], 't_cuenta': 3.4, 't_res': 6.4},
                    'textos': [{'t0': 0, 't1': 6.4, 'grande': '¿Cuánto cuesta?', 'bajo': f'{f["nombre"]} · ' + ' · '.join(largos)},
                               {'t0': 6.4, 't1': 9.6, 'sobre': 'Cuesta', 'grande': precio, 'clase': 'xl' if len(precio) <= 10 else '', 'bajo': 'Sin comisión para el comprador'}]})
    return out


def que_compras(fichas, dest, vuelta=0):
    """«Qué compras en Madrid por…»: tres casas de la red de precio parecido y barrios distintos, una detrás de otra."""
    for k in range(5):
        tope = (300000, 500000, 200000, 750000, 1000000)[(vuelta + k) % 5]
        casas, vistos = [], set()
        for f in sorted(fichas, key=lambda x: abs(int(x['precio']) - tope * .95)):
            if tope * .8 <= int(f['precio']) <= tope * 1.04 and f['lugar'] not in vistos and len(f['fotos']) >= 3:
                casas.append(f); vistos.add(f['lugar'])
        if len(casas) >= 3: break
    else:
        return None
    casas = sorted(casas[:3], key=lambda x: int(x['precio']))
    textos = [{'sobre': 'Madrid, hoy', 'grande': f'Qué compras por {num(tope)} €', 'clase': 'l'}]
    for i, f in enumerate(casas):
        textos.append({'sobre': f'{i + 1} de 3 · {f["lugar_largo"]}', 'grande': num(f['precio']) + ' €', 'clase': 'xl' if int(f['precio']) < 1000000 else '', 'fichas': [f['tipo']] + f['datos_largos']})
    t, fotos = _seguidos(textos), []
    for i, f in enumerate(casas):
        ff, b = _fotos(f), textos[i + 1]
        t0 = 0 if i == 0 else b['t0']
        fotos += [{'src': ff[0], 'v': 'a', 't0': t0}, {'src': ff[1], 'v': 'b', 't0': t0 + (.2 if t0 else 0)}, {'src': ff[2], 'v': 'a', 't0': round((b['t0'] + b['t1']) / 2, 1)}]
    fotos.sort(key=lambda x: x['t0'])
    fin = {'foto': _fotos(casas[0])[0], 'nombre': '¿Cuál te quedas?', 'precio': 'Las tres, en ' + WEB + '/inmuebles', 'datos': 'Sin comisión para el comprador', 'wa': WHATSAPP, 'web': WEB}
    return {'tipo': 'recorrido', 'salida': str(dest / 'que-compras.mp4'), 'fotos': fotos, 'cierre': t, 'total': t + CIERRE, 'fin': fin, 'textos': textos}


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
    comparado = que_compras(fichas, dest, num_lote)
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
