#!/usr/bin/env python3
"""Une los estilos de propitae.es en un solo archivo limpio: assets/css/propitae.css.

Cada página carga solo dos hojas: la Biblioteca (letra, colores, piezas) y propitae.css (lo propio de esta web).
propitae.css es la única hoja propia: se edita a mano y este script la deja limpia (quita reglas que ninguna
página usa con purgecss, y cualquier letra o color del diseño anterior que se cuele).

Uso: python3 tools/estilos.py   (lo llama tools/generar.py al final). Necesita purgecss: npm i -g purgecss
"""
import pathlib, re, subprocess, tempfile, os, shutil

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CSS = RAIZ / 'assets' / 'css'
FUENTES = ['propitae.css']
DESTINO = CSS / 'propitae.css'
CABECERA = ('/* Propitae · estilos propios de propitae.es. Se edita aquí; tools/estilos.py la deja limpia.\n'
            '   La letra, los colores y las piezas vienen de la Biblioteca (biblioteca.clickia.io). */\n')

# colores del diseño anterior -> su equivalente en la Biblioteca
COLORES = {'#00A0DC': 'var(--azul)', '#0CCAFF': 'var(--enlace-oscuro, #2997ff)', '#007DB0': 'var(--enlace)',
           '#7FCFEE': '#2997ff', '#0B0B0C': 'var(--tinta)', '#25262A': '#424245', '#F2F4F5': 'var(--fondo-2)',
           '#44474C': 'var(--tinta-2)', '#D5D9DD': 'var(--linea)', '#8A8F96': '#86868b'}


def limpiar(css):
    css = re.sub(r'@font-face\s*{[^}]*}', '', css)
    css = re.sub(r'@import[^;]*;', '', css)
    # toda la letra es la de la Biblioteca (salvo la de código)
    css = re.sub(r'font-family\s*:\s*(?![^;}]*mono)[^;}]*', 'font-family:var(--font-sans)', css)
    css = re.sub(r'font-style\s*:\s*italic', 'font-style:normal', css)
    for viejo, nuevo in COLORES.items():
        css = re.sub(re.escape(viejo), nuevo, css, flags=re.I)
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    css = re.sub(r'\n\s*\n+', '\n', css)
    return css.strip() + '\n'


def paginas():
    for p in RAIZ.rglob('*.html'):
        r = p.relative_to(RAIZ).as_posix()
        if not r.startswith(('.git/', 'node_modules/', 'tools/')):
            yield str(p)


def main():
    junto = '\n'.join((CSS / f).read_text(encoding='utf-8') for f in FUENTES if (CSS / f).exists())
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / 'todo.css').write_text(junto, encoding='utf-8')
    js = [str(p) for p in (RAIZ / 'assets' / 'js').rglob('*.js')] if (RAIZ / 'assets' / 'js').exists() else []
    purge = shutil.which('purgecss') or '/tmp/purga/node_modules/.bin/purgecss'
    subprocess.run([purge, '--css', str(tmp / 'todo.css'), '--content', *paginas(), *js, '--output', str(tmp),
                    '--safelist', 'es-visible', 'abierto', 'activo', 'visible', 'oculto', 'is-open', 'open', 'show'],
                   check=True, capture_output=True)
    DESTINO.write_text(CABECERA + limpiar(re.sub(r'^/\*.*?\*/\n', '', (tmp / 'todo.css').read_text(encoding='utf-8'), count=1, flags=re.S)), encoding='utf-8')
    print(f'propitae.css: {DESTINO.stat().st_size // 1024} KB (antes {len(junto.encode()) // 1024} KB en {len(FUENTES)} hojas)')


if __name__ == '__main__':
    main()
