#!/usr/bin/env python3
"""Propitae · avisa a los buscadores de lo que ha cambiado hoy (IndexNow: Bing y los que comparten su aviso). Sin cuenta.

  python3 tools/avisar.py             → manda las direcciones con fecha de hoy en sitemap.xml
  python3 tools/avisar.py --todo      → manda todo el mapa (solo la primera vez)
  python3 tools/avisar.py --comprobar → las cuenta, sin mandar nada

Google no participa: a él le llega por sitemap.xml. Norma: https://www.indexnow.org/documentation
"""
import datetime, json, pathlib, re, sys, urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CLAVE = '19e5d158e6214b36a654cc7c94ccd0ae'  # pública por norma: es el nombre y el contenido de un .txt en la raíz de la web


def direcciones(todo=False, hoy=None):
    hoy = hoy or datetime.date.today().isoformat()
    urls = re.findall(r'<url><loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?', (RAIZ / 'sitemap.xml').read_text(encoding='utf-8'))
    return [u for u, f in urls if todo or f == hoy]


def main():
    urls = direcciones('--todo' in sys.argv)
    if '--comprobar' in sys.argv or not urls:
        print(f'{len(urls)} direcciones'); return
    cuerpo = json.dumps({'host': 'propitae.es', 'key': CLAVE, 'keyLocation': f'https://propitae.es/{CLAVE}.txt', 'urlList': urls}).encode()
    pet = urllib.request.Request('https://api.indexnow.org/indexnow', cuerpo, {'Content-Type': 'application/json; charset=utf-8'})
    try:
        with urllib.request.urlopen(pet, timeout=30) as r: print(f'{len(urls)} direcciones avisadas: {r.status}')
    except Exception as e:  # un aviso perdido no puede tumbar la publicación
        print('Aviso no enviado:', e)


if __name__ == '__main__':
    main()
