"""Dosieres en PDF de todos los inmuebles (propios y de la red), con la plantilla de la marca actual.

    python3 tools/dosier.py            # genera los que falten o hayan cambiado
    python3 tools/dosier.py --todos    # los rehace todos
    python3 tools/dosier.py --html SLUG   # deja el HTML en /tmp para revisarlo

Lee los mismos datos que generar.py (inmuebles/inmuebles.json + red.fichas()) y escribe cada PDF en
la ruta de su campo «dossier» o, si no lo tiene, en /dossier/<slug>-PROPITAE.pdf.
La plantilla sigue la Biblioteca (biblioteca.clickia.io/v1): fondo blanco y gris claro, Inter, un solo azul,
fotos con esquinas redondeadas y píldoras; nada de fondos negros ni letra con serifa.
Necesita Chrome o Chromium (variable CHROME, o google-chrome / chromium en el PATH).
"""
import hashlib, html, json, os, pathlib, shutil, subprocess, sys, tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'tools'))
E = lambda s: html.escape(str(s if s is not None else ''), quote=True)
VERSION = '2026-12-10'  # cambia este valor si cambias la plantilla: se rehacen todos
MAX_FOTOS = 12
BIB = 'https://biblioteca.clickia.io/v1'


def num(n):
    return f'{n:,.0f}'.replace(',', '.')


def eur(n):
    return f'{num(n)} €'


def ruta_pdf(i):
    return i.get('dossier') or f"/dossier/{i['slug']}-PROPITAE.pdf"


def datos():
    import red
    propios = json.loads((RAIZ / 'inmuebles/inmuebles.json').read_text(encoding='utf-8'))['inmuebles']
    return propios + red.fichas()


TMP = pathlib.Path(tempfile.mkdtemp(prefix='dosier-'))


def jpg(origen, ancho=1300):
    """Copia la foto en JPEG y a su tamaño de página: Chrome mete el JPEG tal cual y el PDF pesa poco."""
    from PIL import Image
    destino = TMP / (hashlib.sha1(str(origen).encode()).hexdigest()[:12] + '.jpg')
    if not destino.exists():
        im = Image.open(origen).convert('RGBA')
        fondo = Image.new('RGBA', im.size, (255, 255, 255, 255))  # las fotos del equipo vienen recortadas
        im = Image.alpha_composite(fondo, im).convert('RGB')
        if im.width > ancho:
            im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
        im.save(destino, 'JPEG', quality=80, optimize=True, progressive=True)
    return destino.as_uri()


def foto(i, codigo):
    return jpg(RAIZ / 'inmuebles' / i['slug'] / 'fotos' / f'{codigo}.webp')


CSS = """
@page{size:1440px 810px;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#fff}
body{font-family:Inter,-apple-system,"Helvetica Neue",Arial,sans-serif;color:#1d1d1f;-webkit-font-smoothing:antialiased;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pg{width:1440px;height:810px;position:relative;overflow:hidden;page-break-after:always;background:#fff;padding:62px 72px}
.pg.gris{background:#f5f5f7}
.top{display:flex;justify-content:space-between;align-items:center;height:30px}
.top img{height:27px;width:auto}
.top span{font-size:16px;color:#6e6e73;font-weight:500}
.foot{position:absolute;left:72px;right:72px;bottom:36px;display:flex;justify-content:space-between;font-size:13px;color:#86868b;border-top:1px solid #d2d2d7;padding-top:15px}
.eye{font-size:17px;font-weight:600;color:#0071e3;margin-bottom:14px}
h1{font-size:58px;line-height:1.05;font-weight:700;letter-spacing:-.025em}
h2{font-size:56px;line-height:1.06;font-weight:700;letter-spacing:-.025em}
h2.m{font-size:40px;line-height:1.12}
.gr{color:#86868b}
.sub{font-size:22px;line-height:1.4;color:#6e6e73;margin-top:18px;font-weight:500}
.precio{font-size:52px;font-weight:700;letter-spacing:-.02em;margin-top:28px}
.lugar{font-size:16px;color:#6e6e73;margin-top:6px}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:24px}
.chip{border:1px solid #d2d2d7;border-radius:980px;padding:8px 14px;font-size:15px;color:#6e6e73;background:#fff;white-space:nowrap}
.chip b{color:#1d1d1f;font-weight:600;margin-right:5px}
.ph{border-radius:30px;object-fit:cover;display:block;width:100%;height:100%}
.cap{font-size:14px;color:#86868b;margin-top:10px}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:36px}
.tile{background:#fff;border-radius:22px;padding:22px 24px}
.tile .n{font-size:38px;font-weight:700;letter-spacing:-.02em}
.tile .l{font-size:15px;color:#6e6e73;margin-top:4px}
.p{font-size:20px;line-height:1.55;color:#6e6e73;margin-top:18px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:36px}
.card{background:#fff;border-radius:22px;padding:28px 28px 30px;min-height:170px}
.card b{display:block;font-size:22px;font-weight:600;letter-spacing:-.01em;margin-bottom:8px}
.card span{font-size:17px;line-height:1.5;color:#6e6e73}
.tabla{width:100%;border-collapse:collapse;margin-top:28px}
.tabla th,.tabla td{text-align:left;padding:11px 0;border-bottom:1px solid #d2d2d7;font-size:17px}
.tabla th{font-weight:500;color:#6e6e73;width:52%}
.tabla td{font-weight:600}
.btn{display:inline-flex;align-items:center;border-radius:980px;padding:17px 28px;font-size:19px;font-weight:600}
.b1{background:#0071e3;color:#fff}
.b2{border:1px solid #1d1d1f;color:#1d1d1f}
"""


def pagina(cuerpo, derecha, n, pie, gris=False):
    return (f'<section class="pg{" gris" if gris else ""}"><div class="top"><img src="{BIB}/marca/propitae-tinta.svg" alt="Propitae">'
            f'<span>{E(derecha)}</span></div>{cuerpo}<div class="foot"><span>{E(pie)}</span><span>propitae.es · {n:02d}</span></div></section>')


def documento(i, solo_portada=False):
    fotos = i['fotos'][:MAX_FOTOS]
    pron = i.get('pronombre', 'la')
    pie = f"{i['titulo']} · Ref. {i['ref']}"
    zona_corta = i['zona'].split(',')[0]
    remate = i.get('titulo_remate') or ''
    paginas = []
    n = 1

    def add(cuerpo, derecha, gris=False):
        nonlocal n
        paginas.append(pagina(cuerpo, derecha, n, pie, gris))
        n += 1

    # 1 · portada
    chips = [f'<span class="chip"><b>{num(i["superficie"])} m²</b>construidos</span>' if i.get('superficie') else '',
             f'<span class="chip"><b>{num(i["parcela"])} m²</b>parcela</span>' if i.get('parcela') else '',
             f'<span class="chip"><b>{i["habitaciones"]}</b>{"habitación" if i["habitaciones"] == 1 else "habitaciones"}</span>' if i.get('habitaciones') else '',
             f'<span class="chip"><b>{i["banos"]}</b>{"baño" if i["banos"] == 1 else "baños"}</span>' if i.get('banos') else '']
    estado = 'Vendido' if i.get('estado') == 'Vendido' else ('En exclusiva' if i.get('exclusiva') else 'En venta')
    add(f'''<div style="display:grid;grid-template-columns:560px 1fr;gap:56px;margin-top:40px">
<div style="padding-top:8px"><div class="eye">{E(i['tipo'])} · {E(estado)}</div>
<h1 style="font-size:{54 if len(i['titulo']) <= 46 else 46}px">{E(i['titulo'])}{'' if remate else '.'}{f'<br><span class="gr">{E(remate)}.</span>' if remate else ''}</h1>
<div class="precio">{eur(i['precio'])}</div><div class="lugar">{E(i['zona'])} · {E(i['municipio'])}</div>
<div class="chips">{''.join(chips)}</div></div>
<div style="height:600px"><img class="ph" src="{foto(i, fotos[0][0])}" alt=""></div></div>''', f'{estado} · {zona_corta}')

    if solo_portada:
        return envolver(i, paginas)

    # 2 · cifras
    tiles = [(f'{num(i["superficie"])} m²', 'construidos') if i.get('superficie') else None,
             (f'{num(i["parcela"])} m²', 'de parcela') if i.get('parcela') else ((f'{num(i["superficie_util"])} m²', 'útiles') if i.get('superficie_util') else None),
             (i.get('habitaciones'), 'habitaciones' if i.get('habitaciones') != 1 else 'habitación') if i.get('habitaciones') else None,
             (i.get('banos'), 'baños' if i.get('banos') != 1 else 'baño') if i.get('banos') else None,
             (i.get('ano'), 'año de construcción') if i.get('ano') else None,
             (i.get('planta'), 'planta') if i.get('planta') else ((i['orientacion'].split(',')[0], 'orientación') if i.get('orientacion') else None),
             (f'{num(round(i["precio"] / i["superficie"]))} €', 'por m²') if i.get('superficie') else None]
    tiles = [t for t in tiles if t][:6]
    f2 = fotos[1] if len(fotos) > 1 else fotos[0]
    add(f'''<div style="display:grid;grid-template-columns:1fr 540px;gap:56px;margin-top:48px">
<div><div class="eye">{E(i.get('nombre_bloque', 'La casa'))}</div><h2>Todo en cifras.<br><span class="gr">De un vistazo.</span></h2>
<div class="tiles">{''.join(f'<div class="tile"><div class="n">{E(a)}</div><div class="l">{E(b)}</div></div>' for a, b in tiles)}</div></div>
<div><div style="height:500px"><img class="ph" src="{foto(i, f2[0])}" alt=""></div>{'' if ': foto ' in f2[1] else f'<div class="cap">{E(f2[1])}</div>'}</div></div>''', 'En cifras', gris=True)

    # 3 · la casa
    f3 = fotos[2] if len(fotos) > 2 else fotos[-1]
    texto = ''.join(f'<p class="p">{E(p)}</p>' for p in i.get('descripcion', [])[:3])
    add(f'''<div style="display:grid;grid-template-columns:520px 1fr;gap:56px;margin-top:40px">
<div style="height:600px"><img class="ph" src="{foto(i, f3[0])}" alt=""></div>
<div style="padding-top:8px"><div class="eye">{E(i.get('nombre_bloque', 'La casa'))}</div><h2 class="m">{E(i['entrada'])}</h2>{texto}</div></div>''',
        i.get('nombre_bloque', 'La casa'))

    # 4 · lo que la hace única
    if i.get('rasgos'):
        unica = 'único' if pron == 'lo' else 'única'
        add(f'''<div style="margin-top:40px"><div class="eye">Lo mejor</div><h2>Lo que {pron} hace {unica}.</h2>
<div class="cards">{''.join(f'<div class="card"><b>{E(a)}</b><span>{E(b)}</span></div>' for a, b in i['rasgos'][:6])}</div></div>''',
            f'Lo que {pron} hace {unica}', gris=True)

    # fotos: una grande y dos a la derecha por página
    resto = fotos[3:] if len(fotos) > 3 else []
    for k in range(0, len(resto), 3):
        grupo = resto[k:k + 3]
        if len(grupo) == 1:
            cuerpo = f'<div style="height:620px;margin-top:36px"><img class="ph" src="{foto(i, grupo[0][0])}" alt=""></div>'
        else:
            derecha = ''.join(f'<div style="height:{302 if len(grupo) == 3 else 620}px"><img class="ph" src="{foto(i, g[0])}" alt=""></div>' for g in grupo[1:])
            cuerpo = (f'<div style="display:grid;grid-template-columns:1.6fr 1fr;gap:16px;margin-top:36px;height:620px">'
                      f'<div><img class="ph" src="{foto(i, grupo[0][0])}" alt=""></div><div style="display:grid;gap:16px">{derecha}</div></div>')
        add(cuerpo, 'Fotos')

    # ficha técnica
    tabla = [('Precio', eur(i['precio'])), ('Superficie construida', f"{num(i['superficie'])} m²" if i.get('superficie') else None),
             ('Superficie útil', f"{num(i['superficie_util'])} m²" if i.get('superficie_util') else None), ('Parcela', f"{num(i['parcela'])} m²" if i.get('parcela') else None),
             ('Planta', i.get('planta')), ('Habitaciones', i.get('habitaciones')), ('Baños', i.get('banos')), ('Año de construcción', i.get('ano')),
             ('Estado', i.get('conservacion')), ('Certificado energético', i.get('certificado')), ('Orientación', i.get('orientacion')),
             ('IBI', f"{num(i['ibi_anual'])} €/año" if i.get('ibi_anual') else None), ('Comunidad', i.get('comunidad')),
             ('Disponibilidad', i.get('disponibilidad')), ('Referencia', i['ref'])]
    tabla = [(a, b) for a, b in tabla if b]
    mitad = (len(tabla) + 1) // 2
    col = lambda filas: '<table class="tabla"><tbody>' + ''.join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in filas) + '</tbody></table>'
    com = i.get('comodidades') or []
    add(f'''<div style="margin-top:40px"><div class="eye">Ficha técnica</div><h2>Los datos.</h2>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:56px">{col(tabla[:mitad])}{col(tabla[mitad:])}</div>
{f'<div class="chips" style="margin-top:28px">{"".join(f"<span class=chip>{E(c)}</span>" for c in com[:12])}</div>' if com else ''}</div>''', 'Ficha técnica')

    # potencial (solo si lo tiene)
    if i.get('potencial'):
        add(f'''<div style="margin-top:40px"><div class="eye">Potencial</div><h2>{E(i.get('potencial_titulo') or 'Imagina tu vida aquí')}.</h2>
<div class="cards">{''.join(f'<div class="card"><b>{E(a)}</b><span>{E(b)}</span></div>' for a, b in i['potencial'][:6])}</div></div>''', 'Potencial', gris=True)

    # cierre
    equipo = lambda nombre: jpg(RAIZ / 'assets/img' / f'{nombre}.webp', 700)
    add(f'''<div style="display:grid;grid-template-columns:1fr 590px;gap:64px;margin-top:40px">
<div style="padding-top:30px"><div class="eye">Tu próxima casa</div><h2 style="font-size:60px">Ven a verla.<br><span class="gr">Te va a enamorar.</span></h2>
<p class="p" style="font-size:21px;margin-top:24px">Te {pron} enseñamos cuando mejor te venga. <b style="color:#1d1d1f">¿Necesitas financiación?</b> Te ayudamos a conseguir tu hipoteca.</p>
<div style="display:flex;gap:12px;margin-top:34px"><span class="btn b1">Pedir visita · 665 288 919</span><span class="btn b2">propitae.es</span></div>
<div style="margin-top:38px;font-size:19px;font-weight:600">Wilson y Alexandra</div>
<div style="font-size:16px;color:#6e6e73;margin-top:3px">Tus asesores en Propitae · hola@propitae.es</div></div>
<div style="background:#f5f5f7;border-radius:30px;padding:24px;display:grid;grid-template-columns:1fr 1fr;gap:16px;height:560px">
<img class="ph" src="{equipo('wilson')}" alt="" style="border-radius:22px;object-position:center 20%">
<img class="ph" src="{equipo('alexandra')}" alt="" style="border-radius:22px;object-position:center 20%"></div></div>''', 'Con el respaldo de Huspy')

    return envolver(i, paginas)


def envolver(i, paginas):
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{E(i["titulo"])} · Propitae</title>'
            f'<link rel="stylesheet" href="{BIB}/biblioteca.css?v=2"><style>{CSS}</style></head><body>{"".join(paginas)}</body></html>')


def chrome():
    for c in (os.environ.get('CHROME'), shutil.which('google-chrome'), shutil.which('chromium'), shutil.which('chromium-browser'),
              '/opt/pw-browsers/chromium', *sorted(pathlib.Path('/opt/pw-browsers').glob('chromium-*/chrome-linux*/chrome'))):
        if c and pathlib.Path(c).is_file():
            return str(c)
    sys.exit('No encuentro Chrome: define la variable CHROME con su ruta.')


def huella(i):
    fotos = [(p[0], (RAIZ / 'inmuebles' / i['slug'] / 'fotos' / f'{p[0]}.webp').stat().st_size) for p in i['fotos'][:MAX_FOTOS]]
    return hashlib.sha1(json.dumps([VERSION, i, fotos], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def imprimir(i, exe):
    with tempfile.TemporaryDirectory() as tmp:
        fuente = pathlib.Path(tmp) / 'dosier.html'
        fuente.write_text(documento(i), encoding='utf-8')
        salida = RAIZ / ruta_pdf(i).lstrip('/')
        salida.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', '--allow-file-access-from-files',
                        f'--print-to-pdf={salida}', '--virtual-time-budget=8000', fuente.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        # portada en JPG (720 × 405) para la página propitae.es/dossier/
        fuente.write_text(documento(i, solo_portada=True), encoding='utf-8')
        captura = pathlib.Path(tmp) / 'portada.png'
        subprocess.run([exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                        '--window-size=1440,810', f'--screenshot={captura}', '--virtual-time-budget=8000', fuente.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        from PIL import Image
        portada = salida.parent / 'portadas' / (salida.stem + '.jpg')
        portada.parent.mkdir(exist_ok=True)
        Image.open(captura).convert('RGB').resize((720, 405), Image.LANCZOS).save(portada, 'JPEG', quality=84, optimize=True)
        return salida


def main():
    args = sys.argv[1:]
    todos = datos()
    if args[:1] == ['--html']:
        i = next(x for x in todos if x['slug'] == args[1])
        destino = pathlib.Path(tempfile.gettempdir()) / f"{i['slug']}.html"
        destino.write_text(documento(i), encoding='utf-8')
        print(destino)
        return
    registro_ruta = RAIZ / 'dossier/huellas.json'
    registro = json.loads(registro_ruta.read_text(encoding='utf-8')) if registro_ruta.exists() else {}
    exe = chrome()
    hechos = 0
    for i in todos:
        if not i.get('fotos'):
            continue
        h = huella(i)
        pdf = RAIZ / ruta_pdf(i).lstrip('/')
        if '--todos' not in args and registro.get(i['slug']) == h and pdf.exists():
            continue
        imprimir(i, exe)
        registro[i['slug']] = h
        hechos += 1
        print(f'  dosier: {ruta_pdf(i)} ({pdf.stat().st_size // 1024} KB)')
    vivos = {i['slug'] for i in todos}
    registro = {k: v for k, v in sorted(registro.items()) if k in vivos}
    registro_ruta.write_text(json.dumps(registro, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{hechos} dosieres generados, {len(todos)} inmuebles.')


if __name__ == '__main__':
    main()
