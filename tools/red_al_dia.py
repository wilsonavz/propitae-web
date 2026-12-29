#!/usr/bin/env python3
"""Propitae · la red al día (16/12/2026). Lo usa cada día el agente de Operaciones.

  python3 tools/red_al_dia.py CAMBIOS.json --privado RED-PRIVADO.json [--permisos PERMISOS.json]
      Aplica a inmuebles/red.json las altas y bajas del día y escribe el resumen en la salida.
  python3 tools/red_al_dia.py --comprobar
      Solo revisa red.json (lo pasa la acción «Red al día» antes de publicar).
  python3 tools/red_al_dia.py --publico   (con el JSON en la variable de entorno CAMBIOS)
      Lo usa la acción «Red al día» cuando la lanza el programa del CRM (19/12/2026, sin Claude): el CRM ya ha
      aplicado permisos, privados y vendidos con sus datos privados, y aquí solo llegan datos que salen en la web:
      {"altas": [ficha sin id de Huspy ni compañero], "bajas": ["PT-XXX-NN"], "precios": {"PT-XXX-NN": euros},
      "usadas": {"refs": [], "slugs": []}}. «precios» (29/12/2026): los que han cambiado en Huspy.
      El CRM sabe qué ref le tocó a cada alta por su primera foto.

CAMBIOS.json = {"altas": [ficha, …], "bajas": ["<id de Huspy o ref PT>", …], "comprobados": ["<id de Huspy>", …]}
Cada ficha es lo que devuelve leer-ficha.js en la pestaña de Huspy (con «huspy_id», «pol», «st» y «tel_companero»).

Reglas que el programa no deja saltar:
  - nada privado de Huspy (POCKET) ni que no esté a la venta;
  - solo compañeros con permiso «si» (y, si tienen «solo», únicamente esos inmuebles);
  - fuera lo que no se puede enseñar (no recibe visitas, ocupado, nuda propiedad, sin cambio de uso…);
  - en red.json nunca id de Huspy, compañero, teléfono, número de portal ni coordenadas.
Los ids de Huspy y teléfonos viven solo en el archivo privado (fuera del repositorio).
"""
import argparse, datetime, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import red  # noqa: E402

CLAVES = {'ref', 'slug', 'estado', 'indexar', 'calle', 'barrio', 'zona', 'tipo', 'padre', 'precio', 'm2', 'dorm', 'banos', 'ano',
          'cond', 'disp', 'vista', 'amen', 'ori', 'ener', 'ibi', 'com', 'alta', 'fotos', 'cal', 'pies', 'tags', 'planta'}
COD = {'Madrid': 'MAD', 'Alcalá de Henares': 'ALC', 'San Sebastián de los Reyes': 'SSR', 'Tres Cantos': 'TRC', 'Coslada': 'COS',
       'El Escorial': 'ESC', 'San Lorenzo de El Escorial': 'SLE', 'Las Rozas de Madrid': 'LRZ', 'Villanueva de la Cañada': 'VCA',
       'Pozuelo de Alarcón': 'POZ', 'Torrejón de Ardoz': 'TOR', 'Parla': 'PAR', 'Campo Real': 'CRE', 'Getafe': 'GET',
       'Leganés': 'LEG', 'Alcorcón': 'ALR', 'Móstoles': 'MOS', 'Fuenlabrada': 'FUE', 'Majadahonda': 'MAJ', 'Boadilla del Monte': 'BOA'}
FUERA = [(r'no recibe visitas|sin visitas', 'no recibe visitas'), (r'okupa|ocupaci[oó]n ilegal|ocupad[oa] ilegal', 'ocupado'),
         (r'nuda propiedad', 'nuda propiedad'), (r'sin cambio de uso|cambio de uso (?:en tr[aá]mite|pendiente|sin terminar)', 'sin cambio de uso'),
         (r'subasta', 'subasta'), (r'jap[oó]n|niseko|hotel101|dub[aá]i|extranjero', 'inversión fuera de España')]
MIN_FOTOS = 5
MAX_ALTAS = 10  # como mucho 10 fichas de Huspy al día (normas de plataformas, 11/12)
REF = re.compile(r'^PT-[A-Z]{3}-\d{2,3}$')
FOTO = re.compile(r'^[0-9A-Za-z_-]{10,64}$')


def ener(v):
    if isinstance(v, dict):
        v = next((x for x in v.values() if isinstance(x, str) and re.fullmatch(r'[A-G]', x)), '')
    return v if isinstance(v, str) and re.fullmatch(r'[A-G]', v or '') else None


def codigo(muni):
    if muni in COD:
        return COD[muni]
    s = re.sub(r'^(el|la|los|las|san|santa)-', '', red.slug(muni)).replace('-', '')
    return (s[:3] or 'MAD').upper()


def comprobar(lista):
    """Errores de red.json (vacío = bien)."""
    err, refs, slugs = [], set(), set()
    for e in lista:
        r = e.get('ref', '?')
        if not REF.match(r): err.append(f'{r}: ref mal formada')
        if r in refs: err.append(f'{r}: ref repetida')
        if e.get('slug') in slugs: err.append(f'{r}: slug repetido')
        refs.add(r); slugs.add(e.get('slug'))
        if set(e) - CLAVES: err.append(f'{r}: datos que no pueden salir en la web: {sorted(set(e) - CLAVES)}')
        if not e.get('precio') or not e.get('fotos'): err.append(f'{r}: sin precio o sin fotos')
        if any(not FOTO.match(str(f)) for f in e.get('fotos', [])): err.append(f'{r}: id de foto raro')
        if re.search(r'\d', e.get('calle', '')): err.append(f'{r}: la calle lleva número')
    return err


def entrada(x, ref, usados):
    barrio, _, muni = red.lugar(x)
    calle = red.calle_publica(x)
    if calle and calle.lower() not in (x.get('titulo') or '').lower():
        calle = ''  # solo la calle que el compañero ya enseña en el título de su anuncio
    nombre = red.tipo(x)[0]
    dorm = x.get('dorm') or 0
    hab = f'{dorm}-dormitorio{"s" if dorm != 1 else ""}-' if dorm else ''
    base = red.slug(f'{nombre} {hab} en venta {calle or barrio}')
    if red.slug(muni) not in base: base += '-' + red.slug(muni)
    s = base if base not in usados else f'{base}-{x.get("m2")}m2'
    if s in usados: s = f'{base}-{ref.lower()}'
    usados.add(s)
    e = {'ref': ref, 'slug': s, 'estado': 'En venta', 'indexar': True}
    for k in ('barrio', 'zona', 'tipo', 'padre', 'precio', 'm2', 'dorm', 'banos', 'ano', 'cond', 'disp', 'vista', 'amen', 'ori', 'ibi', 'com', 'alta'):
        if x.get(k) not in (None, '', []): e[k] = x[k]
    if calle: e['calle'] = calle
    if ener(x.get('ener')): e['ener'] = ener(x.get('ener'))
    e['fotos'] = [f for f in x.get('fotos', [])][:red.N_FOTOS]
    c = x.get('cal') or []
    if isinstance(c, dict): c = [c.get('heatingType'), c.get('heatingFuel')]
    if c and c[0]: e['cal'] = {'heatingType': c[0], 'heatingFuel': c[1] if len(c) > 1 else None}
    if 'EXCLUSIVE' in (x.get('tags') or []): e['tags'] = ['EXCLUSIVE']
    return e, muni


def motivo_fuera(x, permisos, conocidos):
    hid = x.get('huspy_id')
    if not hid: return 'sin id de Huspy'
    if hid in conocidos: return 'ya publicado o retirado antes'
    if 'POCKET' in json.dumps(x.get('pol') or '').upper(): return 'privado en Huspy (POCKET)'
    if (x.get('st') or 'ACTIVE').upper() not in ('ACTIVE', 'PUBLISHED', 'AVAILABLE', 'FOR_SALE'): return f'no está a la venta ({x.get("st")})'
    p = permisos.get(re.sub(r'\D', '', str(x.get('tel_companero') or ''))[-9:])
    if not p or p.get('permiso') != 'si': return 'compañero sin permiso «si»'
    if p.get('solo') and hid not in p['solo']: return 'el compañero solo autorizó otros inmuebles'
    if len(x.get('fotos') or []) < MIN_FOTOS: return f'menos de {MIN_FOTOS} fotos'
    if not x.get('precio'): return 'sin precio'
    texto = f"{x.get('titulo', '')} {x.get('desc', '')}".lower()
    for pat, por in FUERA:
        if re.search(pat, texto): return por
    return ''


def euros(n):
    p = f'{n:,}'
    return p.replace(',', '.') + ' €', '€' + p


def propios(precios, raiz=None):
    """Precio nuevo en la cartera propia: inmuebles.json (también en sus textos), la lista de dosieres y las dos portadas."""
    raiz = raiz or red.DATOS.parents[1]
    ruta = raiz / 'inmuebles/inmuebles.json'
    doc, hechos = json.loads(ruta.read_text(encoding='utf-8')), []
    for n, e in enumerate(doc['inmuebles']):
        p, antes = precios.get(e['ref']), e['precio']
        if type(p) is not int or p <= 0 or p == antes: continue
        cambia = lambda t: t.replace(euros(antes)[0], euros(p)[0]).replace(euros(antes)[1], euros(p)[1])
        doc['inmuebles'][n] = {**json.loads(cambia(json.dumps(e, ensure_ascii=False))), 'precio': p}
        lista = raiz / 'dossier/lista.json'
        L = json.loads(lista.read_text(encoding='utf-8'))
        for x in L:
            if e.get('dossier', '').endswith('/' + x['archivo']): x['precio'] = euros(p)[0]
        lista.write_text(json.dumps(L, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        for f in ('index.html', 'en/index.html'):
            h = (raiz / f).read_text(encoding='utf-8').split('\n')
            (raiz / f).write_text('\n'.join(cambia(l) if e['slug'] in l else l for l in h), encoding='utf-8')
        hechos.append({'ref': e['ref'], 'antes': antes, 'precio': p})
    if hechos: ruta.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return hechos


PRIVADO = {'huspy_id', 'tel_companero', 'companero', 'sku', 'desc', 'pol', 'st'}


def publico(lista, cambios):
    """Altas y bajas que manda el CRM (solo datos públicos). Devuelve el resumen; cambia «lista»."""
    res = {'altas': [], 'bajas': [], 'precios': [], 'fuera': []}
    quitar = {str(r) for r in cambios.get('bajas', [])}
    if quitar:
        antes = {e['ref'] for e in lista}
        lista[:] = [e for e in lista if e['ref'] not in quitar]
        res['bajas'] = sorted(antes - {e['ref'] for e in lista})
    nuevos = cambios.get('precios') or {}
    for e in lista:
        p = nuevos.get(e['ref'])
        if type(p) is int and p > 0 and p != e['precio']:
            res['precios'].append({'ref': e['ref'], 'antes': e['precio'], 'precio': p})
            e['precio'] = p
    usadas = cambios.get('usadas') or {}
    usados = {e['slug'] for e in lista} | set(usadas.get('slugs') or [])
    todas = [e['ref'] for e in lista] + [r for r in (usadas.get('refs') or []) if REF.match(str(r))]
    fotos_web = {(e.get('fotos') or [''])[0] for e in lista}
    for x in cambios.get('altas', [])[:MAX_ALTAS]:
        x = {k: v for k, v in x.items() if k not in PRIVADO}
        por = ''
        if len(x.get('fotos') or []) < MIN_FOTOS: por = f'menos de {MIN_FOTOS} fotos'
        elif not x.get('precio'): por = 'sin precio'
        elif x['fotos'][0] in fotos_web: por = 'ya está en la web'
        else:
            for pat, motivo in FUERA:
                if re.search(pat, (x.get('titulo') or '').lower()): por = motivo; break
        if por:
            res['fuera'].append({'foto': (x.get('fotos') or [''])[0], 'por': por}); continue
        _, _, muni = red.lugar(x)
        cod = codigo(muni)
        n = max([int(r.split('-')[2]) for r in todas if r.split('-')[1] == cod] or [0]) + 1
        ref = f'PT-{cod}-{n:02d}'
        e, muni = entrada(x, ref, usados)
        lista.insert(0, e); todas.append(ref); fotos_web.add(e['fotos'][0])
        res['altas'].append({'ref': ref, 'slug': e['slug'], 'foto': e['fotos'][0]})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cambios', nargs='?')
    ap.add_argument('--privado')
    ap.add_argument('--permisos')
    ap.add_argument('--comprobar', action='store_true')
    ap.add_argument('--publico', action='store_true')
    a = ap.parse_args()
    doc = json.loads(red.DATOS.read_text(encoding='utf-8'))
    lista = doc['inmuebles']
    if a.publico:
        import os
        cambios = json.loads(os.environ.get('CAMBIOS') or '{}')
        res = publico(lista, cambios)
        err = comprobar(lista)
        if err:
            print(json.dumps({'error': err}, ensure_ascii=False, indent=1)); sys.exit(1)
        red.DATOS.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        res['precios'] += propios(cambios.get('precios') or {})
        res['publicados'] = len(lista)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    if a.comprobar:
        err = comprobar(lista)
        print('\n'.join(err) or f'red.json bien: {len(lista)} inmuebles')
        sys.exit(1 if err else 0)
    if not (a.cambios and a.privado):
        ap.error('faltan CAMBIOS.json y --privado')
    hoy = datetime.date.today().isoformat()
    cambios = json.loads(pathlib.Path(a.cambios).read_text(encoding='utf-8'))
    priv_p = pathlib.Path(a.privado)
    priv = json.loads(priv_p.read_text(encoding='utf-8'))
    permisos = {}
    if a.permisos:
        for c in json.loads(pathlib.Path(a.permisos).read_text(encoding='utf-8'))['companeros']:
            if c.get('tel'): permisos[re.sub(r'\D', '', c['tel'])[-9:]] = c
    por_hid = {p['huspy_id']: p for p in priv}
    por_ref = {p['ref']: p for p in priv}
    res = {'altas': [], 'bajas': [], 'fuera': [], 'comprobados': 0}

    for clave in cambios.get('bajas', []):
        p = por_hid.get(clave) or por_ref.get(clave)
        if not p or p.get('retirado'): continue
        antes = len(lista)
        lista[:] = [e for e in lista if e['ref'] != p['ref']]
        p['retirado'] = hoy
        if len(lista) < antes: res['bajas'].append({'ref': p['ref'], 'slug': p['slug']})

    for hid in cambios.get('comprobados', []):
        if hid in por_hid: por_hid[hid]['comprobado'] = hoy
    res['comprobados'] = len(cambios.get('comprobados', []))

    usados = {e['slug'] for e in lista} | {p['slug'] for p in priv}
    todas = [p['ref'] for p in priv] + [e['ref'] for e in lista]
    for x in cambios.get('altas', [])[:MAX_ALTAS]:
        por = motivo_fuera(x, permisos, por_hid) if a.permisos else ('falta --permisos')
        if por:
            res['fuera'].append({'huspy_id': x.get('huspy_id'), 'por': por}); continue
        _, _, muni = red.lugar(x)
        cod = codigo(muni)
        n = max([int(r.split('-')[2]) for r in todas if r.split('-')[1] == cod] or [0]) + 1
        ref = f'PT-{cod}-{n:02d}'
        e, muni = entrada(x, ref, usados)
        lista.insert(0, e); todas.append(ref)
        p = {'ref': ref, 'slug': e['slug'], 'huspy_id': x['huspy_id'], 'tel_companero': x.get('tel_companero', ''),
             'precio': x.get('precio'), 'alta_web': hoy, 'comprobado': hoy}
        priv.append(p); por_hid[x['huspy_id']] = p
        res['altas'].append({'ref': ref, 'slug': e['slug'], 'titulo': f"{red.tipo(x)[0]} en {e.get('calle') or e.get('barrio', muni)}",
                             'precio': x.get('precio'), 'url': f'https://propitae.es/inmuebles/{e["slug"]}/'})

    err = comprobar(lista)
    if err:
        print(json.dumps({'error': err}, ensure_ascii=False, indent=1)); sys.exit(1)
    red.DATOS.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    priv_p.write_text(json.dumps(priv, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    # Los que toca comprobar mañana (los que llevan más tiempo sin mirar), para no abrir más de 10 fichas al día.
    vivos = sorted((p for p in priv if not p.get('retirado')), key=lambda p: p.get('comprobado', ''))
    res['comprobar_manana'] = [p['huspy_id'] for p in vivos[:5]]
    res['publicados'] = len(lista)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
