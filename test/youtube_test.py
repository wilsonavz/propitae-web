"""El programa de YouTube, con una red de mentira: no llama a Google ni necesita llaves.
  python3 test/youtube_test.py"""
import contextlib, io, json, os, pathlib, sys, tempfile, urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'tools/redes'))
import youtube as yt  # noqa: E402

LOFT = {'tipo': 'recorrido', 'fecha': '2026-12-29', 'ref': 'PT-SSR-02', 'tiktok': 'Loft en San Sebastián de los Reyes\n200.000 €\n\n1 dormitorio · 1 baño · 40 m²\nPlaza de garaje y ascensor.\n\n¿Quieres verlo? Escríbenos por WhatsApp al 665 288 919.\nMás fotos y todos los datos en propitae.es (enlace en el perfil).\n\nRef. PT-SSR-02\n\n#madrid #inmobiliaria'}
CUAL = {'tipo': 'cual', 'fecha': '2026-12-28', 'ref': 'tres', 'tiktok': 'Tres casas en Madrid. ¿Cuál te quedas?\nEscribe 1, 2 o 3.\n\n1 · Lista · 74 m² · 679.000 €\n2 · Malasaña · 69 m² · 685.000 €\n3 · Chueca · 54 m² · 695.000 €\n\nLas tres están en propitae.es (enlace en el perfil).\n\n#pisosmadrid'}
CUESTA = {'tipo': 'adivinanza', 'fecha': '2026-12-31', 'ref': 'PT-MAD-01', 'tiktok': '¿Cuánto dirías que cuesta?\n\nPiso en Chamberí\n2 dormitorios · 80 m²\n\nLa respuesta, en el vídeo. ¿Has acertado?\n\n#madrid'}

# textos
assert yt.textos(LOFT)[0] == 'Loft en San Sebastián de los Reyes · 1 dormitorio · 1 baño · 40 m²'
assert yt.textos(CUAL)[0] == '¿Cuál te quedas? Lista, Malasaña o Chueca'
assert yt.textos(CUESTA)[0] == '¿Cuánto dirías que cuesta? Piso en Chamberí'
assert yt.textos(LOFT)[1].endswith('Ref. PT-SSR-02\n\nPrecio a 29/12/2026.\n\n#madrid #inmobiliaria')
assert 'Precio a' not in yt.textos(CUESTA)[1]
assert yt.textos(LOFT)[2] == ['madrid', 'inmobiliaria']
for v in (LOFT, CUAL, CUESTA, {**LOFT, 'tiktok': 'Casa ' * 60 + '\n1 baño · 9 m²'}):
    t, d, _ = yt.textos(v)
    assert 0 < len(t) <= 100 and '€' not in t and len(d.encode()) <= 5000 and 'en el perfil' not in d

# uno al día, y nada mientras esté apagado
si = {'encendido': True, 'canal': 'UCpropitae', 'privacidad': 'public'}
assert 'apagado' in yt.toca(LOFT, {'encendido': False}, {})
assert yt.toca(LOFT, si, {}) == '' and 'ya está' in yt.toca(LOFT, si, {'2026-12-29': {}})
assert yt.toca({**LOFT, 'tipo': 'foto'}, si, {})
domingo = [{**LOFT, 'fecha': '2027-01-03', 'tipo': t} for t in ('adivinanza', 'recorrido')]
assert [bool(yt.toca(v, si, {})) for v in domingo] == [True, False], 'con dos vídeos el mismo día sube el recorrido'
semana = json.loads((RAIZ / 'tools/redes/videos.json').read_text())['semana']
for n, dia in enumerate(semana):
    f = f'2027-01-{4 + n:02d}'
    assert sum(not yt.toca({**LOFT, 'fecha': f, 'tipo': t}, si, {}) for t in dia) == 1, f'{f}: un vídeo al día'


class R(io.BytesIO):
    def __init__(self, status, cuerpo=b'', **cab):
        super().__init__(cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode()); self.status, self.headers = status, cab


def red(respuestas, vistas):
    def abrir(req, timeout=0):
        vistas.append(req); r = respuestas.pop(0)
        if isinstance(r, Exception): raise r
        if r.status >= 300: raise urllib.error.HTTPError(req.full_url, r.status, '', r.headers, r)
        return r
    return abrir


LLAVE, CANAL, ABRIR = {'access_token': 'zzz'}, {'items': [{'id': 'UCpropitae', 'snippet': {'title': 'Propitae'}}]}, 'https://subida.invalid/1'
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); (tmp / 'v.mp4').write_bytes(b'0123456789')
    (tmp / 'video.json').write_text(json.dumps({**LOFT, 'mp4': str(tmp / 'v.mp4')}))
    yt.CONF, yt.HECHO, yt.time.sleep = tmp / 'c.json', tmp / 'h.json', lambda s: None

    def prueba(conf, respuestas, claves=True):
        yt.CONF.write_text(json.dumps(conf)); yt.HECHO.write_text('{}')
        for s in yt.SECRETOS: os.environ[s] = 'secreto-' + s if claves else ''
        vistas = []; urllib.request.urlopen = red(respuestas, vistas); dicho = io.StringIO()
        with contextlib.redirect_stdout(dicho): cod = yt.subir(tmp)
        assert 'secreto-' not in dicho.getvalue() and 'zzz' not in dicho.getvalue(), 'la llave no se imprime'
        assert not respuestas, 'quedan llamadas sin hacer'
        return cod, vistas, json.loads(yt.HECHO.read_text()), dicho.getvalue()

    # apagado o sin secretos: ni una llamada
    cod, vistas, _, _ = prueba({'encendido': False}, []); assert (cod, vistas) == (0, [])
    cod, vistas, _, _ = prueba(si, [], claves=False); assert (cod, vistas) == (1, [])
    # subida normal
    cod, vistas, hecho, _ = prueba(si, [R(200, LLAVE), R(200, CANAL), R(200, Location=ABRIR), R(200, {'id': 'abc'})])
    datos = json.loads(vistas[2].data)
    assert cod == 0 and hecho['2026-12-29']['id'] == 'abc' and vistas[3].data == b'0123456789'
    assert datos['status'] == {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False} and datos['snippet']['title'] == yt.textos(LOFT)[0]
    # se corta a mitad: sigue por donde iba, sin abrir otra subida
    cod, vistas, hecho, _ = prueba(si, [R(200, LLAVE), R(200, CANAL), R(200, Location=ABRIR), ConnectionResetError(), R(308, Range='bytes=0-3'), R(200, {'id': 'abc'})])
    assert cod == 0 and vistas[-1].data == b'456789' and vistas[-1].headers['Content-range'] == 'bytes 4-9/10'
    # se corta justo al final: el vídeo ya estaba entero
    cod, vistas, hecho, _ = prueba(si, [R(200, LLAVE), R(200, CANAL), R(200, Location=ABRIR), TimeoutError(), R(200, {'id': 'abc'})])
    assert cod == 0 and hecho['2026-12-29']['id'] == 'abc'
    # llave caducada, canal que no es, cupo agotado: falla y no apunta nada
    cod, _, hecho, dicho = prueba(si, [R(400, {'error': 'invalid_grant'})]); assert cod == 1 and not hecho and 'invalid_grant' in dicho
    otro = {'items': [{'id': 'UCotro', 'snippet': {'title': 'Otro'}}]}
    cod, vistas, hecho, _ = prueba(si, [R(200, LLAVE), R(200, otro)]); assert cod == 1 and not hecho and len(vistas) == 2
    cod, _, hecho, dicho = prueba(si, [R(200, LLAVE), R(200, CANAL), R(403, {'error': {'errors': [{'reason': 'quotaExceeded'}]}})])
    assert cod == 1 and not hecho and 'quotaExceeded' in dicho

print('YouTube: textos, uno al día, cortes y errores, bien')
