#!/usr/bin/env python3
"""Publica un artículo aprobado en la Revisión del día (30/12/2026).

Lo lanza la acción «Artículo del blog» (.github/workflows/articulo.yml) cuando Wilson o Alexandra pulsan Publicar en el CRM
(propitae-crm, src/publicar.js). Recibe por entorno SLUG y MD (cabecera JSON, línea «---» y texto), lo comprueba y lo escribe en
tools/blog/<slug>.md con la fecha de hoy y el orden siguiente. Las páginas las rehace después «Generar páginas».
"""
import datetime, json, os, pathlib, re, sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FALTA = ('titulo', 'titulo_seo', 'descripcion', 'entradilla', 'categoria', 'claves', 'respuesta', 'faq', 'fuentes', 'cta')
CATEGORIAS = ('Vender', 'Comprar', 'Hipotecas', 'Inversión')
DESTINOS = ('vender/', 'casa/', 'inmuebles/', 'financiacion/')


def montar(slug, md, hoy, orden, hay_foto):
    """El .md que se guarda. ValueError si algo no cuadra."""
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug) or len(slug) > 80:
        raise ValueError('dirección no válida')
    if '\n---\n' not in md:
        raise ValueError('sin cabecera')
    arriba, cuerpo = md.replace('\r\n', '\n').split('\n---\n', 1)
    c, cuerpo = json.loads(arriba), cuerpo.strip()
    vacios = [k for k in FALTA if not c.get(k)]
    if vacios:
        raise ValueError('falta ' + ', '.join(vacios))
    if c['categoria'] not in CATEGORIAS or len(c['cta']) != 4 or c['cta'][3] not in DESTINOS:
        raise ValueError('categoría o cierre no válidos')
    if any(len(f) != 2 or not str(f[1]).startswith('https://') for f in c['fuentes']):
        raise ValueError('fuentes no válidas')
    if len(cuerpo.split()) < 500 or not re.search(r'^## ', cuerpo, re.M):
        raise ValueError('texto corto o sin secciones')
    if re.search(r'<\s*(script|iframe|style)|javascript:', cuerpo + arriba, re.I):
        raise ValueError('código en el texto')
    c.update(orden=orden, autor='wilson', fecha=hoy, modificado=hoy)
    if hay_foto:
        c['imagen'] = f'/assets/img/blog/{slug}.jpg'
    else:   # la web pone la de su categoría
        c.pop('imagen', None); c.pop('imagen_alt', None)
    return json.dumps(c, ensure_ascii=False, indent=2) + '\n---\n' + cuerpo + '\n'


def main():
    slug, md, blog = os.environ.get('SLUG', ''), os.environ.get('MD', ''), RAIZ / 'tools/blog'
    ordenes = [json.loads(f.read_text(encoding='utf-8').split('\n---\n', 1)[0]).get('orden', 0) for f in blog.glob('*.md')]
    try:
        texto = montar(slug, md, datetime.date.today().isoformat(), max(ordenes, default=0) + 1, (RAIZ / f'assets/img/blog/{slug}.jpg').exists())
    except ValueError as e:
        sys.exit(f'No se publica: {e}')
    destino = blog / f'{slug}.md'
    if destino.exists():
        print('Ya estaba publicado'); return
    destino.write_text(texto, encoding='utf-8')
    print(f'Listo: tools/blog/{slug}.md')


if __name__ == '__main__':
    main()
