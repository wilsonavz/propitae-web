"""Las redes no se repiten (28/12/2026). Simula dos meses de publicaciones sin hacer imágenes ni llamar a Meta.
  python3 test/redes_test.py"""
import datetime, json, pathlib, sys
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'tools/redes'))
import publicar, redes  # noqa: E402

conf_semana = Counter(t for d in json.loads((RAIZ / 'tools/redes/videos.json').read_text())['semana'] for t in d)
videos = sum(conf_semana[t] for t in redes.VIDEOS_TIPOS)
assert (videos, conf_semana['carrusel'], conf_semana['consejo'], conf_semana['foto']) == (8, 7, 1, 5), f'la semana es 8 vídeos, 8 carruseles y 5 fotos: {conf_semana}'
conf = json.loads((RAIZ / 'tools/redes/videos.json').read_text())
fichas = sorted([f for f in redes.preparar() if len(f['fotos']) >= 4], key=lambda f: f['ref'])
por = {f['ref']: f for f in fichas}
hecho = {'_videos': {}}
sueltas, trios, musicas, consejos, formatos = [], [], [], [], Counter()
dia0 = datetime.date(2027, 1, 4)
for n in range(60):
    dia = (dia0 + datetime.timedelta(days=n)).isoformat()
    toca = publicar.horas_de(conf, dia)
    assert len(toca) == 3 and 'carrusel' in toca and set(toca) & set(redes.VIDEOS_TIPOS), f'{dia}: tres piezas distintas, con un carrusel de casa y un vídeo'
    for tipo, hora in toca.items():
        formatos[tipo] += 1
        if tipo in redes.VIDEOS_TIPOS: musicas.append(redes.musica_del_dia(hecho))
        if tipo == 'cual':
            casas = redes.trio(fichas, hecho, dia)
            refs = [f['ref'] for f in casas]
            assert len({f['lugar'] for f in casas}) == 3, f'{dia}: tres barrios distintos'
            assert not set(refs) & redes.FLOJAS
            trios.append(frozenset(refs)); x = {'ref': 'tres', 'refs': refs}
        elif tipo == 'consejo' and redes.consejo_del_dia(hecho):
            x = {'ref': redes.consejo_del_dia(hecho)['id']}; consejos.append(x['ref'])
        else:
            f = redes.casa_del_dia(tipo, fichas, hecho, dia)[0]
            assert not (tipo in ('foto', 'adivinanza') and f['ref'] in redes.FLOJAS)
            sueltas.append(f['ref']); x = {'ref': f['ref']}
        hecho['_videos'].setdefault(dia, {})[tipo] = {**x, 'instagram': {'id': '1', 'fecha': f'{dia} {hora}'}, 'facebook': {'id': '1', 'fecha': f'{dia} {hora}'}}

hueco = min(len(sueltas) if r not in sueltas[i + 1:] else sueltas[i + 1:].index(r) + 1 for i, r in enumerate(sueltas))
assert hueco >= 12, f'una casa vuelve a salir a las {hueco} publicaciones'
grupo = lambda r: (por[r]['tipo'], por[r]['lugar'])
seguidas = [d for d in range(len(sueltas) - 3) if grupo(sueltas[d]) in map(grupo, sueltas[d + 1:d + 4])]
assert not seguidas, 'dos casas del mismo edificio o barrio demasiado seguidas'
assert all(t not in trios[i + 1:i + 7] for i, t in enumerate(trios)), 'el mismo trío de casas en menos de tres semanas'
assert all(a != b for a, b in zip(musicas, musicas[1:])) and len(set(musicas)) >= 5, 'la música se repite'
otro, nuestro = {'username': 'vecina'}, {'username': 'propitae'}
assert publicar.sin_contestar([otro, {**otro, 'replies': {'data': [nuestro]}}, {**otro, 'replies': {'data': [otro]}}, nuestro], 'propitae') == 2
todos = [c['id'] for c in json.loads((RAIZ / 'tools/redes/consejos.json').read_text())]
assert consejos == todos, 'cada consejo sale una vez y después el hueco es de una casa'
assert publicar.video_toca(datetime.datetime(2027, 1, 4, 7, 10, tzinfo=publicar.MADRID), {}) == (conf['semana'][0][0], '2027-01-04')
assert publicar.video_toca(datetime.datetime(2027, 1, 4, 11, 10, tzinfo=publicar.MADRID), {}) is None
print(f'Redes: bien. {dict(formatos)}; casas distintas: {len(set(sueltas))}; una casa tarda {hueco} publicaciones o más en volver; tríos distintos: {len(set(trios))} de {len(trios)}')
