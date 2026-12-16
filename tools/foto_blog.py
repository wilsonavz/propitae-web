#!/usr/bin/env python3
"""Prepara la foto de un artículo del blog. Ningún artículo se publica sin foto.

Uso: python3 tools/foto_blog.py <slug-del-artículo> <foto.jpg>

De una foto (apaisada, de 1.600 px de ancho o más, con permiso de uso: propia o de Unsplash) saca las tres
copias que usa la web en assets/img/blog/: <slug>.webp (artículo), <slug>-p.webp (listas) y <slug>.jpg (al compartir).
Después, en la cabecera de tools/blog/<slug>.md:  "imagen": "/assets/img/blog/<slug>.jpg", "imagen_alt": "Qué se ve".
"""
import pathlib, sys
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    nombre, origen = sys.argv[1], pathlib.Path(sys.argv[2])
    im = Image.open(origen).convert('RGB')
    w, h = im.size
    if w < 1200:
        sys.exit(f'La foto mide {w} px de ancho: hace falta una de 1.200 o más.')
    alto = round(w * 9 / 16)
    if alto <= h:
        arriba = int((h - alto) * 0.45)
        im = im.crop((0, arriba, w, arriba + alto))
    else:
        ancho = round(h * 16 / 9)
        izq = (w - ancho) // 2
        im = im.crop((izq, 0, izq + ancho, h))
    destino = RAIZ / 'assets/img/blog'
    destino.mkdir(parents=True, exist_ok=True)
    grande = im.resize((1600, 900), Image.LANCZOS)
    grande.save(destino / f'{nombre}.webp', quality=76, method=6)
    grande.save(destino / f'{nombre}.jpg', quality=80, optimize=True)
    im.resize((640, 360), Image.LANCZOS).save(destino / f'{nombre}-p.webp', quality=72, method=6)
    print(f'Listo: assets/img/blog/{nombre}.webp, {nombre}-p.webp y {nombre}.jpg')


if __name__ == '__main__':
    main()
