#!/usr/bin/env python3
"""Pasa los estilos de propitae.es a la Biblioteca (06/12/2026): quita mayúsculas forzadas, cursivas
serif y pesos 700/800, y cambia los colores retirados por los de la Biblioteca. Solo toca CSS
(archivos .css y bloques <style>). Se puede ejecutar varias veces."""
import pathlib, re
RAIZ = pathlib.Path(__file__).resolve().parent.parent
COLORES = {'#DDD8CF': 'var(--linea)', '#E4E1DA': 'var(--linea)', '#D5D9DD': 'var(--linea)', '#D9DCDF': 'var(--linea)',
           '#F7F5F1': 'var(--fondo-2)', '#EEEBE5': 'var(--fondo-2)', '#E6F5FB': 'var(--fondo-2)', '#F2F4F5': 'var(--fondo-2)',
           '#0B0B0C': 'var(--tinta)', '#25262A': 'var(--tinta)', '#33363A': 'var(--tinta)',
           '#00A0DC': 'var(--azul)', '#007DB0': 'var(--enlace)', '#44474C': 'var(--tinta-2)', '#55585D': 'var(--tinta-2)',
           '#6B6F75': 'var(--tinta-2)', '#8A8F94': 'var(--tinta-3)', '#BFC3C7': 'var(--tinta-3)'}
def css(t):
    t = re.sub(r'text-transform:\s*uppercase;?', '', t)
    t = re.sub(r'letter-spacing:\s*\.(?:0[4-9]|1\d)em', 'letter-spacing:-.01em', t)
    t = re.sub(r'font-weight:\s*(?:700|800|900)', 'font-weight:600', t)
    t = re.sub(r'font-style:\s*italic', 'font-style:normal', t)
    for a, b in COLORES.items():
        t = re.sub(re.escape(a) + r'(?![0-9A-Fa-f])', b, t, flags=re.I)
    return t
n = 0
for p in RAIZ.rglob('*'):
    r = p.relative_to(RAIZ).as_posix()
    if r.startswith(('.git/', 'node_modules/')) or r.endswith(('puente.css', 'marca.css', 'fonts.css')):
        continue
    if p.suffix == '.css':
        s = p.read_text(encoding='utf-8'); o = s; s = css(s)
    elif p.suffix == '.html' or r == 'tools/generar.py':
        s = p.read_text(encoding='utf-8'); o = s
        s = re.sub(r'(<style[^>]*>)(.*?)(</style>)', lambda m: m.group(1) + css(m.group(2)) + m.group(3), s, flags=re.S)
        s = re.sub(r'style="([^"]*)"', lambda m: 'style="' + css(m.group(1)) + '"', s)
    else:
        continue
    if s != o:
        p.write_text(s, encoding='utf-8'); n += 1
print(n, 'archivos pasados a la Biblioteca')
