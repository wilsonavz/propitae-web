#!/usr/bin/env python3
"""Propitae · máquina de redes con los inmuebles de la red.

Lee inmuebles/red.json (la misma fuente que la web), elige el lote del día y saca,
de cada inmueble, todo lo que hace falta para publicarlo:

  carrusel/01..07.jpg   4:5 (1080×1350): portada, 5 fotos y cierre      → Instagram, Facebook, TikTok (fotos)
  video.mp4             9:16 (1080×1920), unos 14 s con transiciones     → Reels, TikTok, estados de WhatsApp
  video-b.mp4           «Por dentro»: titular, cortes rápidos y un dato por foto (unos 10 s)
  video-c.mp4           «¿Cuánto cuesta?»: las fotos sin precio y el precio al final (unos 13 s)
                        Tres versiones de la misma casa (16/12/2026): se publican las tres y la que más
                        consultas trae es la que se promociona.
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
    # Versión B «Por dentro»: titular sobre la segunda mejor foto, un dato por foto, cierre
    v = lambda sub, k: str(carpeta / sub / f'{k:02d}.jpg')
    sueltos = (f['datos'] + [p for p in f['puntos'] if p not in f['datos']] + [f['estado_corto']] * 5)[:5]
    lista.append({**base, 'modo': 'gancho', 'formato': 'v', 'foto': fotos[1], 'titular': f'{f["nombre"]}, por dentro', 'bajo': base['precio'] + ' · ' + f['lugar_largo'], 'salida': v('video-b', 1)})
    for k in range(5):
        lista.append({**base, 'modo': 'dato', 'formato': 'v', 'foto': fotos[(k + 2) % 6], 'dato': sueltos[k], 'salida': v('video-b', k + 2)})
    lista.append({**base, 'modo': 'cierre', 'formato': 'v', 'foto': fotos[0], 'salida': v('video-b', 7)})
    # Versión C «¿Cuánto cuesta?»: pregunta, fotos sin precio en otro orden, el precio al final
    lista.append({**base, 'modo': 'gancho', 'formato': 'v', 'foto': fotos[2], 'titular': '¿Cuánto dirías que cuesta?', 'bajo': f'{f["tipo"]} en {f["lugar_largo"]}', 'salida': v('video-c', 1)})
    for k, i in enumerate((5, 4, 3, 1)):
        lista.append({**base, 'modo': 'dato', 'formato': 'v', 'foto': fotos[i], 'dato': sueltos[k], 'salida': v('video-c', k + 2)})
    lista.append({**base, 'modo': 'precio', 'formato': 'v', 'foto': fotos[0], 'salida': v('video-c', 6)})
    lista.append({**base, 'modo': 'cierre', 'formato': 'v', 'foto': fotos[0], 'salida': v('video-c', 7)})
    return lista


# Montaje de cada versión: segundos por imagen, duración y tipo de transición (se alternan), segundos del titular y del final
MONTAJES = {
    'video':   {'d': 2.4, 't': 0.5, 'trans': ['fade'], 'primera': 2.4, 'ultima': 3.4},
    'video-b': {'d': 1.3, 't': 0.3, 'trans': ['slideleft', 'slideup'], 'primera': 2.0, 'ultima': 3.0},
    'video-c': {'d': 1.7, 't': 0.4, 'trans': ['smoothleft', 'fade'], 'primera': 2.4, 'ultima': 3.0, 'penultima': 2.6},
}


def video(carpeta, sub='video'):
    """Las 7 imágenes verticales de una versión → vídeo con su montaje: zoom suave y transiciones."""
    m = MONTAJES[sub]; t = m['t']
    imgs = [carpeta / sub / f'{k:02d}.jpg' for k in range(1, 8)]
    durs = [m['primera']] + [m['d']] * 5 + [m['ultima']]
    if 'penultima' in m: durs[5] = m['penultima']
    ent, fil = [], []
    for k, im in enumerate(imgs):
        dur = durs[k]
        ent += ['-loop', '1', '-t', f'{dur}', '-i', str(im)]
        # zoom suave (4 %), alterno: acerca y aleja
        z = f'1+0.04*t/{dur}' if k % 2 == 0 else f'1.04-0.04*t/{dur}'
        fil.append(f"[{k}:v]fps=30,scale=w='trunc(1080*({z})/2)*2':h=-2:eval=frame,crop=1080:1920,setsar=1,format=yuv420p[s{k}]")
    prev, off = 's0', durs[0] - t
    for k in range(1, len(imgs)):
        tr = 'fade' if k == len(imgs) - 1 else m['trans'][(k - 1) % len(m['trans'])]
        fil.append(f'[{prev}][s{k}]xfade=transition={tr}:duration={t}:offset={off:.2f}[x{k}]')
        prev, off = f'x{k}', off + durs[k] - t
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', *ent, '-filter_complex', ';'.join(fil), '-map', f'[{prev}]',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
           str(carpeta / f'{sub}.mp4')]
    subprocess.run(cmd, check=True)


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
    trabajos, resumen = [], []
    for i, f in enumerate(elegidos, 1):
        c = dest / f'{i}-{f["ref"]}'
        (c / 'carrusel').mkdir(parents=True)
        for sub in MONTAJES: (c / sub).mkdir()
        trabajos += piezas(f, c)
        tx = textos(f)
        (c / 'textos.md').write_text(f'# {f["nombre"]} · {num(f["precio"])} € · {f["ref"]}\n\nFicha: {f["url"]}\n\n'
                                     + '\n\n'.join(f'## {k}\n\n```\n{v}\n```' for k, v in tx.items()) + '\n', encoding='utf-8')
        (c / 'substack.html').write_text(substack(f), encoding='utf-8')
        resumen.append((i, f, c))
    (dest / 'trabajos.json').write_text(json.dumps(trabajos, ensure_ascii=False), encoding='utf-8')
    subprocess.run(['node', str(AQUI / 'pintar.mjs'), str(dest / 'trabajos.json'), str(AQUI / 'plantilla.html')], check=True)
    for i, f, c in resumen:
        for sub in MONTAJES: video(c, sub)
        shutil.copy(c / 'video' / '01.jpg', c / 'estado.jpg')
        for sub in MONTAJES: shutil.rmtree(c / sub)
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
