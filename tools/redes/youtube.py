#!/usr/bin/env python3
"""Sube el vídeo del día al canal de YouTube de Propitae: uno al día, el mismo que ya se hace para Instagram y Facebook.

Lo lanza la acción «Vídeos del día» después de publicar en Meta. Apagado de serie: no sube nada hasta que en
tools/redes/youtube.json estén "encendido": true y el identificador del canal, y en GitHub los tres secretos.

  python3 tools/redes/youtube.py textos CARPETA   enseña el título, la descripción y las etiquetas; no llama a nadie
  python3 tools/redes/youtube.py comprobar        dice a qué canal llega la llave; no sube nada
  python3 tools/redes/youtube.py subir CARPETA    sube el vídeo hecho en CARPETA (video.json de redes.py)

Secretos (los pega Wilson en GitHub; nunca en el repositorio): YT_CLIENT_ID, YT_CLIENT_SECRET y YT_REFRESH_TOKEN,
con los permisos youtube.upload y youtube.readonly. La aplicación de Google tiene que estar «En producción»: en
pruebas, la llave caduca a los 7 días.
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
CONF = AQUI / 'youtube.json'
HECHO = AQUI / 'publicado-youtube.json'
SEMANA = AQUI / 'videos.json'
TIPOS = ('recorrido', 'cual', 'adivinanza')   # si un día hay dos vídeos, sube el primero de esta lista
SECRETOS = ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN')
API = 'https://www.googleapis.com'
MADRID = ZoneInfo('Europe/Madrid')


# ---------- textos ----------

def _corta(partes, tope=100):
    """Une con « · » las partes que quepan: YouTube corta el título en 100 letras."""
    t = partes[0][:tope]
    for p in partes[1:]:
        if len(t) + 3 + len(p) > tope:
            break
        t += ' · ' + p
    return t


def textos(v):
    """(título, descripción, etiquetas). Salen del texto ya hecho para las redes, sin inventar nada. El precio va en la
    descripción con su fecha y nunca en el título: el vídeo se queda en el canal aunque el precio cambie."""
    base = v['tiktok'].replace('<', '').replace('>', '')
    lineas = base.split('\n')
    if v['tipo'] == 'cual':
        barrios = [m[1] for m in (re.match(r'[123] · (.+?) · ', x) for x in lineas) if m]
        lugar = f' {", ".join(barrios[:-1])} o {barrios[-1]}' if len(barrios) == 3 else ''
        titulo = f'¿Cuál te quedas?{lugar}'
        titulo = titulo if len(titulo) <= 100 else 'Tres casas en Madrid. ¿Cuál te quedas?'
    elif v['tipo'] == 'adivinanza':
        titulo = _corta(['¿Cuánto dirías que cuesta? ' + lineas[2]])
    else:
        datos = next((x for x in lineas[1:] if 'm²' in x), '')
        titulo = _corta([lineas[0]] + [x for x in datos.split(' · ') if x])
    etiquetas = re.findall(r'#(\w+)', base)
    if '€' in base:
        dia = '/'.join(str(int(x)) for x in reversed(v['fecha'].split('-')))
        cuerpo, sep, tags = base.rpartition('\n\n#')
        base = (cuerpo if sep else base) + f'\n\nPrecio a {dia}.' + (sep + tags if sep else '')
    # en los vídeos verticales de YouTube no se puede pulsar un enlace de la descripción: se manda al del canal
    return titulo, base.replace('enlace en el perfil', 'enlace en el canal'), etiquetas


def toca(v, conf=None, hecho=None):
    """Por qué no sube este vídeo, o '' si sube."""
    conf = json.loads(CONF.read_text()) if conf is None else conf
    hecho = json.loads(HECHO.read_text()) if hecho is None else hecho
    if v['tipo'] not in TIPOS:
        return 'no es un vídeo'
    if not conf.get('encendido'):
        return 'apagado en tools/redes/youtube.json'
    if v['fecha'] in hecho:
        return 'el vídeo de hoy ya está en el canal'
    dia = json.loads(SEMANA.read_text())['semana'][datetime.strptime(v['fecha'], '%Y-%m-%d').weekday()]
    mejor = next((t for t in TIPOS if t in dia), v['tipo'])
    return '' if v['tipo'] == mejor else f'hoy va el de «{mejor}»'


# ---------- YouTube ----------

def _pedir(req, espera=60):
    """(código, cabeceras, cuerpo). Los avisos de error no llevan nunca la llave."""
    try:
        with urllib.request.urlopen(req, timeout=espera) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def _fallo(que, codigo, cuerpo):
    try:
        e = json.loads(cuerpo)['error']
        motivo = e if isinstance(e, str) else (e.get('errors') or [{}])[0].get('reason') or e.get('message', '')
    except (ValueError, KeyError, TypeError):
        motivo = ''
    return RuntimeError(f'YouTube, {que}: {codigo} {motivo}'.strip())


def llave():
    datos = {'client_id': os.environ['YT_CLIENT_ID'].strip(), 'client_secret': os.environ['YT_CLIENT_SECRET'].strip(),
             'refresh_token': os.environ['YT_REFRESH_TOKEN'].strip(), 'grant_type': 'refresh_token'}
    c, _, b = _pedir(urllib.request.Request('https://oauth2.googleapis.com/token', urllib.parse.urlencode(datos).encode()))
    if c != 200:
        raise _fallo('la llave no vale o ha caducado', c, b)
    return json.loads(b)['access_token']


def canal(token):
    """(identificador, nombre) del canal al que llega la llave."""
    c, _, b = _pedir(urllib.request.Request(API + '/youtube/v3/channels?part=snippet&mine=true', headers={'Authorization': 'Bearer ' + token}))
    if c != 200:
        raise _fallo('leer el canal', c, b)
    items = json.loads(b).get('items') or []
    if not items:
        raise RuntimeError('YouTube: esa cuenta no tiene canal.')
    return items[0]['id'], items[0]['snippet']['title']


def enviar(v, token, privacidad):
    titulo, descripcion, etiquetas = textos(v)
    datos = {'snippet': {'title': titulo, 'description': descripcion, 'tags': etiquetas, 'categoryId': '22', 'defaultLanguage': 'es', 'defaultAudioLanguage': 'es'},
             'status': {'privacyStatus': privacidad, 'selfDeclaredMadeForKids': False},
             'paidProductPlacementDetails': {'hasPaidProductPlacement': False}}
    mp4 = Path(v['mp4']).read_bytes()
    c, cab, b = _pedir(urllib.request.Request(
        API + '/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails',
        json.dumps(datos, ensure_ascii=False).encode(), method='POST',
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json; charset=UTF-8',
                 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(len(mp4))}))
    if c != 200:
        raise _fallo('abrir la subida', c, b)
    sitio, desde = cab['Location'], 0
    # Si se corta, se pregunta por dónde iba y se sigue ahí: nunca se abre otra subida, así no sale dos veces
    for intento in range(5):
        try:
            if intento:
                time.sleep(5 * intento)
                c, cab, b = _pedir(urllib.request.Request(sitio, b'', method='PUT', headers={'Content-Range': f'bytes */{len(mp4)}'}))
                if c == 308:
                    r = cab.get('Range')
                    desde = int(r.rsplit('-', 1)[1]) + 1 if r else 0
            if not intento or c == 308:
                c, cab, b = _pedir(urllib.request.Request(sitio, mp4[desde:], method='PUT', headers={
                    'Content-Type': 'video/mp4', 'Content-Range': f'bytes {desde}-{len(mp4) - 1}/{len(mp4)}'}), 300)
        except OSError as e:   # corte de red
            print('YouTube, corte:', type(e).__name__); c, b = 0, b''
            continue
        if c in (200, 201):
            return json.loads(b)['id']
        if c != 308 and c < 500:
            break
    raise _fallo('subir el vídeo', c, b)


def subir(carpeta):
    v = json.loads((Path(carpeta) / 'video.json').read_text())
    conf = json.loads(CONF.read_text())
    hecho = json.loads(HECHO.read_text())
    no = toca(v, conf, hecho)
    if no:
        print('YouTube: no sube,', no)
        return 0
    faltan = [s for s in SECRETOS if not os.environ.get(s, '').strip()]
    if faltan:
        print('YouTube: faltan los secretos', ', '.join(faltan))
        return 1
    try:
        token = llave()
        cid, nombre = canal(token)
        if cid != conf.get('canal'):   # la llave puede ser de otra cuenta de Google: no se sube en un canal que no es
            raise RuntimeError(f'YouTube: la llave es del canal «{nombre}» ({cid}) y no del que dice youtube.json.')
        vid = enviar(v, token, conf.get('privacidad', 'private'))
    except (RuntimeError, OSError) as e:
        print(e)
        return 1
    hecho[v['fecha']] = {'id': vid, 'tipo': v['tipo'], 'ref': v['ref'], 'hora': datetime.now(MADRID).strftime('%H:%M')}
    HECHO.write_text(json.dumps(hecho, ensure_ascii=False, indent=1) + '\n')
    print(f'{v["tipo"]} ({v["ref"]}) subido: https://youtu.be/{vid}')
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['textos']:
        t, d, e = textos(json.loads((Path(a[1]) / 'video.json').read_text()))
        print(t, d, ', '.join(e), sep='\n---\n')
    elif a[:1] == ['comprobar']:
        print('Canal: %s · %s' % canal(llave()))
    elif a[:1] == ['subir']:
        sys.exit(subir(a[1]))
    else:
        sys.exit(__doc__)
