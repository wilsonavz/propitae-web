#!/usr/bin/env python3
"""Publica en Instagram y Facebook de Propitae lo que toca según el calendario.

Lo lanza la acción «Publicar en redes» cada 15 minutos. En cada vuelta publica
como mucho UN inmueble: el primero del calendario cuya hora (de Madrid) ya ha
llegado y que aún no está publicado. Así nunca salen varios de golpe.

  python3 tools/redes/publicar.py            publica lo que toque
  python3 tools/redes/publicar.py comprobar  solo mira que la llave funciona
  python3 tools/redes/publicar.py historias  sube a las historias de Instagram las
        portadas de los destacados (assets/redes/destacados/) que aún no estén subidas
  python3 tools/redes/publicar.py calendario SALIDA/lote-NN AAAA-MM-DD
        añade un lote al calendario a partir de ese día (5 al día) y copia
        las fotos del carrusel a assets/redes/ para que Meta pueda leerlas.

Las piezas del día (acción «Vídeos del día»): fotos, carruseles y vídeos, tres al día, cada uno antes de una punta
de uso de las redes en España. Horas, qué toca cada día de la semana e interruptor en tools/redes/videos.json.
  python3 tools/redes/publicar.py video-toca       dice qué pieza toca ahora (o nada); no necesita llave
  python3 tools/redes/publicar.py video CARPETA    sube la pieza hecha en CARPETA (video.json de redes.py)
  python3 tools/redes/publicar.py ensayo CARPETA   comprueba que Meta acepta las fotos, sin publicar
  python3 tools/redes/publicar.py datos            seguidores, visualizaciones, me gusta y comentarios (solo lee)
  python3 tools/redes/publicar.py comentarios ARCHIVO  publicaciones con comentarios (enlaces y recuentos), para el aviso de la mañana

La llave va en el secreto META_TOKEN de GitHub (token de usuario del sistema
de la cartera de Propitae). Nunca en el repositorio.
"""
import json, os, re, shutil, sys, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
CAL = RAIZ / 'tools/redes/calendario.json'
HECHO = RAIZ / 'tools/redes/publicado-meta.json'
WEB = 'https://propitae.es'
API = 'https://graph.facebook.com/' + os.environ.get('META_VERSION', 'v23.0')
HORAS = ['08:00', '13:30', '17:30', '20:30', '22:00']
MADRID = ZoneInfo('Europe/Madrid')


def leer(p, defecto):
    return json.loads(p.read_text()) if p.exists() else defecto


def guardar(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n')


# ---------- calendario ----------

def bloque(md, titulo):
    m = re.search(r'## ' + re.escape(titulo) + r'\s*\n+```\n(.*?)\n```', md, re.S)
    return m.group(1).strip() if m else ''


def calendario(lote, desde):
    lote = Path(lote)
    cal = leer(CAL, [])
    ya = {x['ref'] for x in cal}
    dirs = sorted((d for d in lote.iterdir() if d.is_dir() and (d / 'textos.md').exists()),
                  key=lambda d: int(d.name.split('-')[0]))
    dia, i = datetime.strptime(desde, '%Y-%m-%d'), 0
    nuevos = 0
    for d in dirs:
        ref = d.name.split('-', 1)[1]
        if ref in ya:
            continue
        md = (d / 'textos.md').read_text()
        destino = RAIZ / 'assets/redes' / lote.name / ref
        destino.mkdir(parents=True, exist_ok=True)
        fotos = []
        for f in sorted((d / 'carrusel').glob('*.jpg')):
            shutil.copy(f, destino / f.name)
            fotos.append(f'/assets/redes/{lote.name}/{ref}/{f.name}')
        cuando = (dia + timedelta(days=i // len(HORAS))).strftime('%Y-%m-%d') + ' ' + HORAS[i % len(HORAS)]
        cal.append({'cuando': cuando, 'ref': ref, 'fotos': fotos,
                    'instagram': bloque(md, 'Instagram'), 'facebook': bloque(md, 'Facebook')})
        i += 1
        nuevos += 1
    guardar(CAL, cal)
    print(f'{nuevos} inmuebles al calendario; último: {cal[-1]["cuando"] if cal else "-"}')


# ---------- Meta ----------

def llamar(ruta, datos=None, token=None):
    url = ruta if ruta.startswith('http') else API + ruta
    q = dict(datos or {})
    q['access_token'] = token
    cuerpo = urllib.parse.urlencode(q).encode()
    if datos is None:
        req = urllib.request.Request(url + ('&' if '?' in url else '?') + cuerpo.decode())
    else:
        req = urllib.request.Request(url, data=cuerpo, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        detalle = e.read().decode(errors='replace')
        raise RuntimeError(f'{ruta}: {e.code} {detalle[:400]}') from None


def cuentas(token):
    paginas = llamar('/me/accounts?fields=id,name,access_token,instagram_business_account', token=token)['data']
    if not paginas:
        raise RuntimeError('La llave no tiene ninguna página asignada (Asignar activos › página de Propitae).')
    pag = next((p for p in paginas if 'propitae' in p['name'].lower()), paginas[0])
    ig = (pag.get('instagram_business_account') or {}).get('id')
    if not ig:
        raise RuntimeError(f'La página «{pag["name"]}» no tiene Instagram profesional vinculado.')
    return pag, ig


def esperar(contenedor, token):
    for _ in range(30):
        st = llamar(f'/{contenedor}?fields=status_code', token=token).get('status_code')
        if st == 'FINISHED':
            return
        if st in ('ERROR', 'EXPIRED'):
            raise RuntimeError(f'Instagram rechazó el contenedor {contenedor}: {st}')
        time.sleep(5)
    raise RuntimeError(f'Instagram no terminó de preparar {contenedor}')


def instagram(it, ig, token):
    hijos = []
    for f in it['fotos']:
        r = llamar(f'/{ig}/media', {'image_url': WEB + f, 'is_carousel_item': 'true'}, token)
        hijos.append(r['id'])
    for h in hijos:
        esperar(h, token)
    c = llamar(f'/{ig}/media', {'media_type': 'CAROUSEL', 'children': ','.join(hijos),
                                 'caption': it['instagram']}, token)['id']
    esperar(c, token)
    return llamar(f'/{ig}/media_publish', {'creation_id': c}, token)['id']


def facebook(it, pag):
    tok = pag['access_token']
    ids = [llamar(f'/{pag["id"]}/photos', {'url': WEB + f, 'published': 'false'}, tok)['id']
           for f in it['fotos']]
    datos = {'message': it['facebook']}
    for n, i in enumerate(ids):
        datos[f'attached_media[{n}]'] = json.dumps({'media_fbid': i})
    return llamar(f'/{pag["id"]}/feed', datos, tok)['id']


TANDA = '2026-12-16'
DESTACADOS = ['inmuebles', 'vender', 'comprar', 'financiar', 'nosotros', 'opiniones']


def historias(token):
    pag, ig = cuentas(token)
    hecho = leer(HECHO, {})
    ya = hecho.setdefault('_historias_' + TANDA, {})   # cada vez que cambian las portadas, tanda nueva
    for k in DESTACADOS:
        if k in ya:
            continue
        c = llamar(f'/{ig}/media', {'media_type': 'STORIES',
                                     'image_url': f'{WEB}/assets/redes/destacados/{k}.jpg?v={TANDA}'}, token)['id']
        esperar(c, token)
        ya[k] = llamar(f'/{ig}/media_publish', {'creation_id': c}, token)['id']
        guardar(HECHO, hecho)
        print(f'Historia {k} publicada')
        time.sleep(75)   # despacio: nunca en ráfaga
    return 0


# ---------- vídeos del día ----------
VIDEOS = RAIZ / 'tools/redes/videos.json'
MARGEN_H = 3   # si la acción llega más de 3 h tarde, ese vídeo se salta: nunca dos seguidos para recuperar


def horas_de(conf, fecha):
    """{tipo: hora} de ese día. A la semana, 8 vídeos, 8 carruseles y 5 fotos (28/12/2026). El mismo tipo no puede ir dos veces
    el mismo día; lo que toca cada día de la semana, en videos.json."""
    return dict(zip(conf['semana'][datetime.strptime(fecha, '%Y-%m-%d').weekday()], conf['horas']))


def video_toca(ahora=None, hecho=None):
    """(tipo, fecha) de la pieza que toca ahora, o None. Uno por vuelta."""
    conf = leer(VIDEOS, {})
    if not conf.get('encendido'):
        return None
    ahora = ahora or datetime.now(MADRID)
    fecha = ahora.strftime('%Y-%m-%d')
    dia = (leer(HECHO, {}) if hecho is None else hecho).get('_videos', {}).get(fecha, {})
    for tipo, hora in sorted(horas_de(conf, fecha).items(), key=lambda x: x[1]):
        h, m = map(int, hora.split(':'))
        tarde = (ahora - ahora.replace(hour=h, minute=m, second=0, microsecond=0)).total_seconds()
        if 0 <= tarde < MARGEN_H * 3600 and not {'instagram', 'facebook'} <= set(dia.get(tipo, {})):
            return tipo, fecha
    return None


def subir(url, ruta, token):
    datos = Path(ruta).read_bytes()
    req = urllib.request.Request(url, data=datos, method='POST', headers={
        'Authorization': 'OAuth ' + token, 'offset': '0', 'file_size': str(len(datos)),
        'Content-Type': 'application/octet-stream'})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'subida: {e.code} {e.read().decode(errors="replace")[:400]}') from None


def reel_instagram(v, ig, token):
    c = llamar(f'/{ig}/media', {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': v['instagram'],
                                 'thumb_offset': str(int(v['portada_s'] * 1000)), 'share_to_feed': 'true'}, token)
    subir(c.get('uri') or f'https://rupload.facebook.com/ig-api-upload/{API.rsplit("/", 1)[1]}/{c["id"]}', v['mp4'], token)
    esperar(c['id'], token)
    return llamar(f'/{ig}/media_publish', {'creation_id': c['id']}, token)['id']


def reel_facebook(v, pag):
    tok = pag['access_token']
    c = llamar(f'/{pag["id"]}/video_reels', {'upload_phase': 'start'}, tok)
    subir(c.get('upload_url') or f'https://rupload.facebook.com/video-upload/{API.rsplit("/", 1)[1]}/{c["video_id"]}', v['mp4'], tok)
    llamar(f'/{pag["id"]}/video_reels', {'video_id': c['video_id'], 'upload_phase': 'finish',
                                         'video_state': 'PUBLISHED', 'description': v['facebook']}, tok)
    return c['video_id']


def historia_instagram(v, ig, token):
    c = llamar(f'/{ig}/media', {'media_type': 'STORIES', 'upload_type': 'resumable'}, token)
    subir(c.get('uri') or f'https://rupload.facebook.com/ig-api-upload/{API.rsplit("/", 1)[1]}/{c["id"]}', v['mp4'], token)
    esperar(c['id'], token)
    return llamar(f'/{ig}/media_publish', {'creation_id': c['id']}, token)['id']


def historia_facebook(v, pag):
    tok = pag['access_token']
    c = llamar(f'/{pag["id"]}/video_stories', {'upload_phase': 'start'}, tok)
    subir(c.get('upload_url') or f'https://rupload.facebook.com/video-upload/{API.rsplit("/", 1)[1]}/{c["video_id"]}', v['mp4'], tok)
    r = llamar(f'/{pag["id"]}/video_stories', {'video_id': c['video_id'], 'upload_phase': 'finish'}, tok)
    return r.get('post_id') or c['video_id']


def foto_instagram(v, ig, token, ensayo=False):
    """Una foto o un carrusel. Con ensayo, Instagram prepara todo pero no se publica."""
    urls = [v['base'] + Path(f).relative_to(v['carpeta']).as_posix() for f in v['fotos']]
    if len(urls) == 1:
        c = llamar(f'/{ig}/media', {'image_url': urls[0], 'caption': v['instagram']}, token)['id']
    else:
        hijos = [llamar(f'/{ig}/media', {'image_url': u, 'is_carousel_item': 'true'}, token)['id'] for u in urls]
        for h in hijos:
            esperar(h, token)
        c = llamar(f'/{ig}/media', {'media_type': 'CAROUSEL', 'children': ','.join(hijos), 'caption': v['instagram']}, token)['id']
    esperar(c, token)
    return c if ensayo else llamar(f'/{ig}/media_publish', {'creation_id': c}, token)['id']


def foto_facebook(v, pag, ensayo=False):
    tok = pag['access_token']
    ids = [llamar(f'/{pag["id"]}/photos', {'url': v['base'] + Path(f).relative_to(v['carpeta']).as_posix(), 'published': 'false'}, tok)['id']
           for f in v['fotos']]
    if ensayo:
        return ids[0]
    return llamar(f'/{pag["id"]}/feed', {'message': v['facebook'],
                  **{f'attached_media[{n}]': json.dumps({'media_fbid': i}) for n, i in enumerate(ids)}}, tok)['id']


def foto_historia_instagram(v, ig, token):
    c = llamar(f'/{ig}/media', {'media_type': 'STORIES', 'image_url': v['base'] + Path(v['historia']).relative_to(v['carpeta']).as_posix()}, token)['id']
    esperar(c, token)
    return llamar(f'/{ig}/media_publish', {'creation_id': c}, token)['id']


def foto_historia_facebook(v, pag):
    tok = pag['access_token']
    f = llamar(f'/{pag["id"]}/photos', {'url': v['base'] + Path(v['historia']).relative_to(v['carpeta']).as_posix(), 'published': 'false'}, tok)['id']
    r = llamar(f'/{pag["id"]}/photo_stories', {'photo_id': f}, tok)
    return r.get('post_id') or f


def leer_pieza(carpeta):
    v = json.loads((Path(carpeta) / 'video.json').read_text())
    v['carpeta'], v['base'] = str(carpeta), os.environ.get('BASE_FOTOS', '').rstrip('/') + '/'
    if v.get('fotos') and not v['base'].startswith('https://'):
        raise RuntimeError('Falta BASE_FOTOS: Instagram solo coge las fotos de una dirección pública.')
    return v


def ensayo(carpeta):
    """Comprueba que Instagram y Facebook aceptan las fotos, sin publicar nada."""
    token = os.environ['META_TOKEN'].strip()
    v = leer_pieza(carpeta)
    pag, ig = cuentas(token)
    print('Instagram la acepta:', foto_instagram(v, ig, token, ensayo=True))
    print('Facebook la acepta:', foto_facebook(v, pag, ensayo=True))
    return 0


def apuntar_seguidores(hecho, pag, ig, token):
    """Una vez al día, los seguidores de las dos cuentas: así se ve si crecen."""
    dia = datetime.now(MADRID).strftime('%Y-%m-%d')
    s = hecho.setdefault('_seguidores', {})
    if dia in s:
        return
    try:
        s[dia] = {'instagram': llamar(f'/{ig}?fields=followers_count', token=token)['followers_count'],
                  'facebook': llamar(f'/{pag["id"]}?fields=followers_count', token=pag['access_token'])['followers_count']}
    except Exception as e:
        print('Seguidores:', e)


def video(carpeta):
    token = os.environ.get('META_TOKEN', '').strip()
    if not token:
        print('Falta el secreto META_TOKEN: no se publica nada.')
        return 1
    v = leer_pieza(carpeta)
    pag, ig = cuentas(token)
    hecho = leer(HECHO, {})
    apuntar_seguidores(hecho, pag, ig, token)
    h = hecho.setdefault('_videos', {}).setdefault(v['fecha'], {}).setdefault(v['tipo'], {'ref': v['ref'], **({'refs': v['refs']} if v.get('refs') else {})})
    fallos = []
    # primero los dos reels; después, el mismo vídeo como historia en las dos (si una historia falla no se repite el reel)
    pasos = ((('instagram', lambda: foto_instagram(v, ig, token)), ('facebook', lambda: foto_facebook(v, pag)),
              ('historia_instagram', lambda: foto_historia_instagram(v, ig, token)),
              ('historia_facebook', lambda: foto_historia_facebook(v, pag))) if v.get('fotos') else
             (('instagram', lambda: reel_instagram(v, ig, token)), ('facebook', lambda: reel_facebook(v, pag)),
              ('historia_instagram', lambda: historia_instagram(v, ig, token)),
              ('historia_facebook', lambda: historia_facebook(v, pag))))
    for red, fn in pasos:
        if red in h:
            continue
        try:
            try:
                pid = fn()
            except RuntimeError as e:   # 29/12/2026: Instagram rechazó la subida de una historia. Aún no hay nada publicado: se repite una vez
                if not str(e).startswith('subida:'):
                    raise
                print(f'{red}: {e} · segundo intento'); time.sleep(20)
                pid = fn()
            h[red] = {'id': pid, 'fecha': datetime.now(MADRID).strftime('%Y-%m-%d %H:%M')}
            print(f'{v["tipo"]} ({v["ref"]}) publicado en {red}')
        except Exception as e:
            fallos.append(f'{red}: {e}')
        guardar(HECHO, hecho)
    if fallos:
        print('\n'.join(fallos))
        return 1
    return 0


def publicar(solo_comprobar=False):
    token = os.environ.get('META_TOKEN', '').strip()
    if not token:
        print('Falta el secreto META_TOKEN: no se publica nada.')
        return 0
    pag, ig = cuentas(token)
    print(f'Página: {pag["name"]} · Instagram conectado')
    if solo_comprobar == 'historias':
        return historias(token)
    if solo_comprobar:
        return 0
    cal, hecho = leer(CAL, []), leer(HECHO, {})
    ahora = datetime.now(MADRID).strftime('%Y-%m-%d %H:%M')
    toca = next((x for x in cal if x['cuando'] <= ahora
                 and not {'instagram', 'facebook'} <= set(hecho.get(x['ref'], {}))), None)
    if not toca:
        print(f'{ahora}: nada pendiente.')
        return 0
    h = hecho.setdefault(toca['ref'], {})
    fallos = []
    for red, fn in (('instagram', lambda: instagram(toca, ig, token)),
                    ('facebook', lambda: facebook(toca, pag))):
        if red in h:
            continue
        try:
            h[red] = {'id': fn(), 'fecha': datetime.now(MADRID).strftime('%Y-%m-%d %H:%M')}
            print(f'{toca["ref"]} publicado en {red}')
        except Exception as e:
            fallos.append(f'{red}: {e}')
        guardar(HECHO, hecho)
    if fallos:
        print('\n'.join(fallos))
        return 1
    return 0


# ---------- datos ----------

def datos():
    """Lo que ya se ve en público de cada publicación (visualizaciones, me gusta, comentarios) y los seguidores.
    Solo lee. El repositorio es público: aquí no se imprime alcance, guardados ni nada interno."""
    token = os.environ.get('META_TOKEN', '').strip()
    pag, ig = cuentas(token)
    tok = pag['access_token']

    def prueba(ruta, t):
        try:
            return llamar(ruta, token=t)
        except Exception as e:
            return {'error': str(e)[:260]}

    print('IG', json.dumps(prueba(f'/{ig}?fields=followers_count,follows_count,media_count', token)))
    print('FB', json.dumps(prueba(f'/{pag["id"]}?fields=followers_count,fan_count', tok)))
    r = prueba(f'/{ig}/media?fields=id,timestamp,media_type,media_product_type,like_count,comments_count,caption&limit=100', token)
    if 'error' in r: print('IG lista', r['error'])
    for m in r.get('data', []):
        v = prueba(f'/{m["id"]}/insights?metric=views', token)
        n = v['data'][0]['values'][0]['value'] if v.get('data') else v.get('error', '')[:160]
        print('IGM', m['timestamp'][:16], m['media_type'], n, m.get('like_count'), m.get('comments_count'), repr((m.get('caption') or '')[:45]), sep='|')
    lista = f'/{pag["id"]}/video_reels?fields=id,created_time,views,description,likes.summary(true).limit(0),comments.summary(true).limit(0)&limit=8'
    reels, despues = [], ''
    while len(reels) < 48:
        r = prueba(lista + (f'&after={despues}' if despues else ''), tok)
        if 'error' in r: print('FB lista', r['error']); break
        reels += r['data']
        despues = ((r.get('paging') or {}).get('cursors') or {}).get('after')
        if not despues or not r['data'] or not r['paging'].get('next'): break
    for m in reels:
        print('FBM', m['created_time'][:16], 'REEL', m.get('views'), *(m.get(k, {}).get('summary', {}).get('total_count') for k in ('likes', 'comments')), repr((m.get('description') or '')[:45]), sep='|')
    return 0


# ---------- comentarios ----------

def sin_contestar(comentarios, yo):
    """Cuántos comentarios de otras personas no tienen todavía una respuesta nuestra."""
    return sum(1 for c in comentarios if c.get('username') != yo
               and not any(r.get('username') == yo for r in (c.get('replies') or {}).get('data', [])))


def aviso(red, m, hecho_de, n, sin):
    tipo, ref = hecho_de.get(m['id'], ('', ''))
    return {'id': red[:2] + m['id'], 'red': red, 'tipo': tipo, 'ref': ref, 'url': m['permalink'], 'fecha': m['fecha'][:10], 'n': n, 'sin': sin}


def comentarios(destino):
    """Publicaciones de los últimos 30 días con comentarios, para avisar en equipo.propitae.es › Revisión de la mañana.
    El archivo es público: solo enlaces y recuentos, nunca quién escribe ni qué dice. De las fotos y carruseles de Facebook
    no hay recuento: a la llave le falta el permiso pages_read_user_content."""
    token = os.environ['META_TOKEN'].strip()
    pag, ig = cuentas(token)
    desde = (datetime.now(MADRID) - timedelta(days=30)).strftime('%Y-%m-%d')
    hecho_de = {x[red]['id']: (tipo, x['ref']) for piezas in leer(HECHO, {}).get('_videos', {}).values() for tipo, x in piezas.items()
                for red in ('instagram', 'facebook') if red in x}
    yo = llamar(f'/{ig}?fields=username', token=token)['username']
    lista = []
    for m in llamar(f'/{ig}/media?fields=id,permalink,timestamp,comments_count,comments.limit(50){{username,replies{{username}}}}&limit=100', token=token)['data']:
        if m.get('comments_count') and m['timestamp'][:10] >= desde:
            vistos = (m.get('comments') or {}).get('data', [])
            # si Meta no enseña los comentarios, no se sabe cuáles faltan: decide quien lo abre
            lista.append(aviso('instagram', {**m, 'fecha': m['timestamp']}, hecho_de, m['comments_count'], sin_contestar(vistos, yo) if vistos else None))
    try:
        reels = llamar(f'/{pag["id"]}/video_reels?fields=id,permalink_url,created_time,comments.summary(true).limit(0)&limit=50', token=pag['access_token'])['data']
    except RuntimeError as e:
        reels = []; print('Facebook:', e)
    for m in reels:
        n = m.get('comments', {}).get('summary', {}).get('total_count') or 0
        if n and m['created_time'][:10] >= desde:
            u = m['permalink_url']
            lista.append(aviso('facebook', {'id': m['id'], 'permalink': u if u.startswith('http') else 'https://www.facebook.com' + u, 'fecha': m['created_time']}, hecho_de, n, None))
    # Los consejos piden comentar y en Facebook no se pueden contar: durante una semana se avisa cada día de que hay que mirarlos.
    # n = días desde que salió, así que lo marcado como contestado vuelve al día siguiente.
    hoy = datetime.now(MADRID).date()
    for dia, piezas in leer(HECHO, {}).get('_videos', {}).items():
        x, dias = piezas.get('consejo', {}), (hoy - datetime.strptime(dia, '%Y-%m-%d').date()).days + 1
        if 'facebook' in x and 1 <= dias <= 7:
            m = {'id': x['facebook']['id'].split('_')[-1], 'permalink': 'https://www.facebook.com/' + x['facebook']['id'], 'fecha': dia}
            lista.append({**aviso('facebook', m, {m['id']: ('consejo', x['ref'])}, dias, None), 'mirar': True})
    guardar(Path(destino), {'cuando': datetime.now(MADRID).isoformat(timespec='minutes'), 'items': sorted(lista, key=lambda x: x['fecha'], reverse=True)})
    print(len(lista), 'publicaciones con comentarios')
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'comentarios':
        sys.exit(comentarios(a[1]))
    if a and a[0] == 'datos':
        sys.exit(datos())
    if a and a[0] == 'calendario':
        calendario(a[1], a[2])
    elif a and a[0] == 'video-toca':
        t = video_toca()
        print(' '.join(t) if t else '')
    elif a and a[0] == 'video':
        sys.exit(video(a[1]))
    elif a and a[0] == 'ensayo':
        sys.exit(ensayo(a[1]))
    else:
        sys.exit(publicar('historias' if a and a[0] == 'historias' else bool(a and a[0] == 'comprobar')))
