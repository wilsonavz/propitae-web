"""El artículo que llega del CRM se comprueba antes de publicarse (tools/articulo.py)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'tools'))
from articulo import montar

CAB = dict(titulo='T', titulo_seo='T', descripcion='d', entradilla='e', categoria='Vender', claves=['a'], respuesta='r', faq=[['p', 'r']],
           fuentes=[['BOE', 'https://www.boe.es/x']], cta=['p', 'q', 'b', 'vender/'], imagen_alt='x', fecha='2020-01-01')
CUERPO = '## Uno\n\n' + 'palabra ' * 600
md = lambda c=CAB, t=CUERPO: json.dumps(c) + '\n---\n' + t

r = montar('un-piso', md(), '2026-12-30', 31, True)
c = json.loads(r.split('\n---\n')[0])
assert (c['orden'], c['fecha'], c['autor'], c['imagen']) == (31, '2026-12-30', 'wilson', '/assets/img/blog/un-piso.jpg')
assert 'imagen' not in json.loads(montar('un-piso', md(), '2026-12-30', 31, False).split('\n---\n')[0])


def falla(*a):
    try:
        montar(*a)
    except ValueError:
        return True


assert falla('../x', md(), '2026-12-30', 1, False), 'dirección que sale de la carpeta'
assert falla('x', CUERPO, '2026-12-30', 1, False), 'sin cabecera'
assert falla('x', md({**CAB, 'fuentes': []}), '2026-12-30', 1, False), 'sin fuentes'
assert falla('x', md(t='## Uno\n\ncorto'), '2026-12-30', 1, False), 'corto'
assert falla('x', md(t=CUERPO + '<script>'), '2026-12-30', 1, False), 'con código'
print('Artículo: bien')
