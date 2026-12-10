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
VERSION = '2026-12-10c'  # cambia este valor si cambias la plantilla: se rehacen todos
MAX_FOTOS = 24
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
.pg.sangre{padding:0}
.top{display:flex;justify-content:space-between;align-items:center;height:30px}
.top img,.logo{height:27px;width:auto;display:block}
.top span{font-size:16px;color:#6e6e73;font-weight:500}
.foot{position:absolute;left:72px;right:72px;bottom:36px;display:flex;justify-content:space-between;font-size:13px;color:#86868b;border-top:1px solid #d2d2d7;padding-top:15px}
.eye{font-size:17px;font-weight:600;color:#0071e3;margin-bottom:12px}
h1{font-size:58px;line-height:1.05;font-weight:700;letter-spacing:-.025em}
h2{font-size:50px;line-height:1.08;font-weight:700;letter-spacing:-.025em}
.gr{color:#86868b}
.precio{font-size:52px;font-weight:700;letter-spacing:-.02em;margin-top:28px}
.lugar{font-size:16px;color:#6e6e73;margin-top:6px}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:24px}
.chip{border:1px solid #d2d2d7;border-radius:980px;padding:8px 14px;font-size:15px;color:#6e6e73;background:#fff;white-space:nowrap}
.chip b{color:#1d1d1f;font-weight:600;margin-right:5px}
.ph{border-radius:28px;object-fit:cover;display:block;width:100%;height:100%}
.bleed{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.media{position:absolute;top:0;height:810px;object-fit:cover}
.cap{font-size:15px;color:#6e6e73;margin-top:12px}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:36px}
.tile{background:#fff;border-radius:22px;padding:22px 24px}
.tile .n{font-size:38px;font-weight:700;letter-spacing:-.02em}
.tile .l{font-size:15px;color:#6e6e73;margin-top:4px}
.p{font-size:20px;line-height:1.55;color:#6e6e73;margin-top:18px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:34px}
.cards.dos{grid-template-columns:1fr 1fr}
.card{background:#fff;border-radius:22px;padding:26px 28px 28px}
.card b{display:block;font-size:22px;font-weight:600;letter-spacing:-.01em;margin-bottom:8px}
.card span{font-size:17px;line-height:1.5;color:#6e6e73}
.cartela{position:absolute;left:48px;bottom:48px;background:#fff;border-radius:24px;padding:26px 34px 28px;max-width:640px;box-shadow:0 8px 40px rgba(0,0,0,.18)}
.cartela .eye{margin-bottom:8px}
.cartela h2{font-size:40px}
.num{position:absolute;right:48px;bottom:48px;background:rgba(255,255,255,.92);border-radius:980px;padding:8px 16px;font-size:14px;font-weight:600;color:#1d1d1f}
.marca{position:absolute;left:48px;top:44px;background:rgba(255,255,255,.92);border-radius:980px;padding:10px 18px}
.marca img{height:22px;display:block}
.col{position:absolute;right:72px}
.dato{display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #d2d2d7;font-size:18px}
.dato span{color:#6e6e73}
.dato b{font-weight:600}
.btn{display:inline-flex;align-items:center;border-radius:980px;padding:17px 28px;font-size:19px;font-weight:600}
.b1{background:#0071e3;color:#fff}
.b2{border:1px solid #1d1d1f;color:#1d1d1f}
"""

# Capítulos de la visita, en orden. Cada foto cae en uno por las palabras de su pie.
# (clave, palabras del pie, antetítulo, titular, ¿la primera foto va a página completa?)
CAPITULOS = [
    ('piscina', ('piscina',), 'La piscina', 'Para disfrutarla con los tuyos', True),
    ('exterior', ('jardín', 'parcela', 'placas', 'vistas', 'arbolado', 'fachada', 'exterior', 'vista aérea', 'barbacoa', 'patio'), 'Exteriores', 'Una vida al aire libre', False),
    ('porche', ('porche', 'pérgola'), 'El porche', 'Sobremesas largas al aire libre', True),
    ('terraza', ('terraza', 'balcón', 'solárium', 'azotea'), 'La terraza', 'Tu rincón al sol', True),
    ('salon', ('salón', 'comedor'), 'El salón', 'Un salón para reunir a toda la familia', True),
    ('estar', ('sala de estar', 'estudio', 'despacho', 'buhardilla'), 'Sala de estar', 'Otra sala para leer, trabajar o descansar', False),
    ('cocina', ('cocina', 'office', 'recibidor', 'escalera', 'entrada', 'pasillo'), 'Cocina y recibidor', 'Una cocina donde caben todos', False),
    ('suite', ('suite', 'principal'), 'Dormitorio principal', 'Tu propio espacio de descanso', False),
    ('dormitorios', ('dormitorio', 'habitación'), 'Dormitorios', 'Una habitación para cada uno', False),
    ('banos', ('baño', 'aseo', 'ducha', 'bañera'), 'Los baños', 'Luz y comodidad cada mañana', False),
    ('bodega', ('bodega',), 'La bodega', 'El rincón de las celebraciones', True),
    ('ocio', ('billar', 'juegos', 'gimnasio', 'garaje', 'trastero', 'lavadero', 'sótano'), 'Ocio y garaje', 'Planes en casa, llueva o haga sol', False),
    ('local', ('escaparate', 'local', 'galería', 'centro comercial', 'interior', 'espacio'), 'El espacio', 'Listo para empezar', False),
]
OTRAS = ('otras', (), 'Más fotos', 'Cada rincón, de cerca', False)


def capitulo_de(pie):
    """El capítulo lo marca la palabra que aparece antes en el pie: «Jardín con comedor exterior» es exterior,
    «Salón con salida al exterior» es salón. «Suite» y «dormitorio principal» siempre mandan."""
    t = pie.lower()
    if 'suite' in t or 'dormitorio principal' in t:
        return 'suite'
    mejor, pos = 'otras', len(t) + 1
    for clave, palabras, *_ in CAPITULOS:
        for w in palabras:
            k = t.find(w)
            if -1 < k < pos:
                mejor, pos = clave, k
    return mejor


def mas_de(ante):
    propios = {'Cocina y recibidor': 'La cocina y la entrada', 'Sala de estar': 'Más rincones para estar', 'Exteriores': 'Más exteriores',
               'Dormitorio principal': 'Más del dormitorio principal', 'Ocio y garaje': 'Más espacios', 'Más fotos': 'Más rincones'}
    if ante in propios:
        return propios[ante]
    a = ante.split(' ', 1)
    return {'El': f'Más del {a[-1]}', 'La': f'Más de la {a[-1]}', 'Los': f'Más {a[-1]}', 'Las': f'Más {a[-1]}'}.get(a[0], f'Más: {ante.lower()}')


def relato(i, usadas):
    """Agrupa las fotos que quedan por estancias, en el orden de una visita. El campo «relato» del inmueble lo puede forzar."""
    if i.get('relato'):
        return [(c['antetitulo'], c['titulo'], [f for f in i['fotos'] if f[0] in c['fotos']], c.get('completa', False)) for c in i['relato']]
    grupos = {}
    for f in i['fotos']:
        if f[0] not in usadas:
            grupos.setdefault(capitulo_de(f[1]), []).append(f)
    if grupos.get('cocina'):  # la cocina abre su capítulo; el recibidor y el pasillo, después
        grupos['cocina'].sort(key=lambda f: 'cocina' not in f[1].lower())
    if grupos.get('suite') and grupos.get('banos'):  # el dormitorio principal, con su baño
        grupos['suite'].append(grupos['banos'].pop(0))
    return [(ante, tit, grupos[clave], completa) for clave, _, ante, tit, completa in CAPITULOS + [OTRAS] if grupos.get(clave)]


def documento(i, solo_portada=False):
    fotos = i['fotos'][:MAX_FOTOS]
    pron = i.get('pronombre', 'la')
    pie = f"{i['titulo']} · Ref. {i['ref']}"
    remate = i.get('titulo_remate') or ''
    generico = lambda f: ': foto ' in f[1]
    logo = f'<img class="logo" src="{BIB}/marca/propitae-tinta.svg" alt="Propitae">'
    paginas = []
    n = 1

    def add(cuerpo, derecha, gris=False):
        nonlocal n
        paginas.append(f'<section class="pg{" gris" if gris else ""}"><div class="top">{logo}<span>{E(derecha)}</span></div>{cuerpo}'
                       f'<div class="foot"><span>{E(pie)}</span><span>propitae.es · {n:02d}</span></div></section>')
        n += 1

    def media(f, cuerpo, ancho=720):
        """Media página de foto a sangre a la izquierda y el contenido a la derecha."""
        nonlocal n
        x = ancho + 80
        paginas.append(f'<section class="pg" style="padding:0"><img class="media" src="{foto(i, f[0])}" style="left:0;width:{ancho}px" alt="">'
                       f'<div class="col" style="left:{x}px;top:62px">{logo}</div><div class="col" style="left:{x}px;top:150px">{cuerpo}</div>'
                       f'<div class="foot" style="left:{x}px"><span>Ref. {E(i["ref"])}</span><span>propitae.es · {n:02d}</span></div></section>')
        n += 1

    def completa(f, ante, tit):
        nonlocal n
        paginas.append(f'<section class="pg sangre"><img class="bleed" src="{foto(i, f[0])}" alt="">'
                       f'<div class="marca">{logo}</div><div class="cartela"><div class="eye">{E(ante)}</div><h2>{E(tit)}</h2></div>'
                       f'<div class="num">{n:02d}</div></section>')
        n += 1

    def fila(fs, ante, tit):
        alto = 470 if len(fs) <= 2 else 430
        celdas = ''.join(f'<div><div style="height:{alto}px"><img class="ph" src="{foto(i, f[0])}" alt=""></div>'
                         + ('' if generico(f) else f'<div class="cap">{E(f[1])}</div>') + '</div>' for f in fs)
        add(f'<div style="margin-top:34px"><div class="eye">{E(ante)}</div><h2>{E(tit)}</h2>'
            f'<div style="display:grid;grid-template-columns:repeat({len(fs)},1fr);gap:20px;margin-top:30px">{celdas}</div></div>', ante)

    estado = 'Vendido' if i.get('estado') == 'Vendido' else ('En exclusiva' if i.get('exclusiva') else 'En venta')

    # 1 · portada: la foto manda
    chips = [f'<span class="chip"><b>{num(i["superficie"])} m²</b>construidos</span>' if i.get('superficie') else '',
             f'<span class="chip"><b>{num(i["parcela"])} m²</b>parcela</span>' if i.get('parcela') else '',
             f'<span class="chip"><b>{i["habitaciones"]}</b>{"habitación" if i["habitaciones"] == 1 else "habitaciones"}</span>' if i.get('habitaciones') else '',
             f'<span class="chip"><b>{i["banos"]}</b>{"baño" if i["banos"] == 1 else "baños"}</span>' if i.get('banos') else '']
    titulo = E(i['titulo']) + ('' if remate else '.') + (f'<br><span class="gr">{E(remate)}.</span>' if remate else '')
    paginas.append(f'<section class="pg" style="padding:0"><img class="media" src="{foto(i, fotos[0][0])}" style="left:560px;width:880px" alt="">'
                   f'<div style="position:absolute;left:72px;top:62px">{logo}</div>'
                   f'<div style="position:absolute;left:72px;top:170px;width:440px"><div class="eye">{E(i["tipo"])} · {E(estado)}</div>'
                   f'<h1 style="font-size:{50 if len(i["titulo"]) <= 40 else 42}px">{titulo}</h1>'
                   f'<div class="precio">{eur(i["precio"])}</div><div class="lugar">{E(i["zona"])} · {E(i["municipio"])}</div>'
                   f'<div class="chips">{"".join(chips)}</div></div>'
                   f'<div style="position:absolute;left:72px;bottom:36px;font-size:13px;color:#86868b">Ref. {E(i["ref"])} · propitae.es</div></section>')
    n += 1
    if solo_portada:
        return envolver(i, paginas)
    usadas = {fotos[0][0]}

    def siguiente(preferido=None):
        f = next((f for f in fotos if f[0] not in usadas and capitulo_de(f[1]) == preferido), None) if preferido else None
        f = f or next((f for f in fotos if f[0] not in usadas), fotos[0])
        usadas.add(f[0])
        return f

    # 2 · cifras
    tiles = [(f'{num(i["superficie"])} m²', 'construidos') if i.get('superficie') else None,
             (f'{num(i["parcela"])} m²', 'de parcela') if i.get('parcela') else ((f'{num(i["superficie_util"])} m²', 'útiles') if i.get('superficie_util') else None),
             (i.get('habitaciones'), 'habitaciones' if i.get('habitaciones') != 1 else 'habitación') if i.get('habitaciones') else None,
             (i.get('banos'), 'baños' if i.get('banos') != 1 else 'baño') if i.get('banos') else None,
             (i.get('ano'), 'año de construcción') if i.get('ano') else None,
             (i.get('certificado'), 'certificado energético') if i.get('certificado') else ((i.get('planta'), 'planta') if i.get('planta') else None)]
    tiles = [t for t in tiles if t][:6]
    f2 = siguiente('exterior')
    add(f'<div style="display:grid;grid-template-columns:1fr 520px;gap:56px;margin-top:44px">'
        f'<div><div class="eye">{E(i.get("nombre_bloque") or "La casa")} en cifras</div><h2>Espacio para vivir<br><span class="gr">sin renunciar a nada.</span></h2>'
        f'<div class="tiles">{"".join(f"<div class=tile><div class=n>{E(a)}</div><div class=l>{E(b)}</div></div>" for a, b in tiles)}</div></div>'
        f'<div style="height:560px"><img class="ph" src="{foto(i, f2[0])}" alt=""></div></div>', 'En cifras', gris=True)

    # 3 · la propiedad: media página de foto y el texto que engancha
    f3 = siguiente('exterior')
    texto = ''.join(f'<p class="p">{E(p)}</p>' for p in i.get('descripcion', [])[:2])
    media(f3, f'<div class="eye">{E(i.get("nombre_bloque") or "La propiedad")}</div><h2 style="font-size:38px;line-height:1.14">{E(i["entrada"])}</h2>{texto}')

    # 4 · lo que la hace única
    if i.get('rasgos'):
        unica = 'único' if pron == 'lo' else 'única'
        add(f'<div style="margin-top:40px"><div class="eye">Lo que {pron} hace {unica}</div><h2>Todo lo que buscas,<br><span class="gr">en un solo sitio.</span></h2>'
            f'<div class="cards">{"".join(f"<div class=card><b>{E(a)}</b><span>{E(b)}</span></div>" for a, b in i["rasgos"][:6])}</div></div>',
            f'Lo que {pron} hace {unica}', gris=True)

    # 5… · la visita, estancia por estancia. Las páginas de foto completa son para lo que enamora;
    # una foto suelta de un capítulo pequeño se suma a la fila anterior si cabe (el baño, junto al dormitorio).
    plan = []
    for ante, tit, fs, grande in relato(i, usadas):
        fs = [f for f in fs if f[0] not in usadas][:7 if grande else 6]  # cada estancia, como mucho dos páginas de fotos más
        if not fs:
            continue
        if grande or len(fs) == 1 or len(fs) >= 5:  # lo que enamora, o una estancia con muchas fotos, abre a toda página
            plan.append(('completa', ante, tit, [fs[0]]))
            fs, tit = fs[1:], mas_de(ante)
        trozos = [fs[:2], fs[2:]] if len(fs) == 4 else [fs[k:k + 3] for k in range(0, len(fs), 3)]  # 4 → 2 + 2, 5 → 3 + 2
        for k, t in enumerate(x for x in trozos if x):
            plan.append(('fila', ante, tit if k == 0 else mas_de(ante), t))
    hueco = 17 - len(paginas) - 2 - (1 if i.get('potencial') else 0)
    for tipo_, ante, tit, fs in plan[:max(hueco, 0)]:
        usadas.update(f[0] for f in fs)
        if tipo_ == 'completa':
            completa(fs[0], ante, tit)
        else:
            fila(fs, ante, tit)

    # el potencial: tarjetas y una foto que invita
    if i.get('potencial'):
        bonitas = [f for f in fotos if capitulo_de(f[1]) in ('exterior', 'piscina', 'terraza', 'salon', 'porche')]
        otra = next((f for f in bonitas if f[0] not in usadas), None) or (bonitas[1] if len(bonitas) > 1 else (fotos[1] if len(fotos) > 1 else fotos[0]))
        add(f'<div style="display:grid;grid-template-columns:1fr 470px;gap:48px;margin-top:40px">'
            f'<div><div class="eye">El potencial</div><h2>{E(i.get("potencial_titulo") or "Imagina tu vida aquí")}.</h2>'
            f'<div class="cards dos" style="margin-top:28px">{"".join(f"<div class=card><b>{E(a)}</b><span>{E(b)}</span></div>" for a, b in i["potencial"][:4])}</div></div>'
            f'<div style="height:580px"><img class="ph" src="{foto(i, otra[0])}" alt=""></div></div>', 'El potencial', gris=True)

    # lo que necesitas saber: foto grande, precio y lo esencial (sin tabla fría)
    datos_ = [('Precio por m²', f"{num(round(i['precio'] / i['superficie']))} €/m²" if i.get('superficie') else None),
              ('Estado', i.get('conservacion')), ('Orientación', i.get('orientacion')), ('Certificado energético', i.get('certificado')),
              ('IBI', f"{num(i['ibi_anual'])} €/año" if i.get('ibi_anual') else None), ('Comunidad', i.get('comunidad')),
              ('Disponibilidad', i.get('disponibilidad'))]
    datos_ = [(a, b) for a, b in datos_ if b][:6]
    com = i.get('comodidades') or []
    resumen = ' · '.join(x for x in (f"{num(i['superficie'])} m²" if i.get('superficie') else '', f"{i['habitaciones']} habitaciones" if i.get('habitaciones') else '',
                                    f"{i['banos']} baños" if i.get('banos') else '', f"parcela de {num(i['parcela'])} m²" if i.get('parcela') else '') if x)
    media(fotos[0], f'<div class="eye">Lo que necesitas saber</div><div style="font-size:64px;font-weight:700;letter-spacing:-.025em">{eur(i["precio"])}</div>'
          f'<div class="lugar" style="font-size:18px">{E(resumen)}</div>'
          f'<div style="margin-top:24px">{"".join(f"<div class=dato><span>{E(a)}</span><b>{E(b)}</b></div>" for a, b in datos_)}</div>'
          + (f'<div class="chips" style="margin-top:22px">{"".join(f"<span class=chip>{E(c)}</span>" for c in com[:8])}</div>' if com else ''), ancho=640)

    # cierre
    equipo = lambda nombre: jpg(RAIZ / 'assets/img' / f'{nombre}.webp', 700)
    add(f'<div style="display:grid;grid-template-columns:1fr 590px;gap:64px;margin-top:40px">'
        f'<div style="padding-top:30px"><div class="eye">Tu próxima casa</div><h2 style="font-size:60px">Ven a verla.<br><span class="gr">Te va a enamorar.</span></h2>'
        f'<p class="p" style="font-size:21px;margin-top:24px">Te {pron} enseñamos cuando mejor te venga. <b style="color:#1d1d1f">¿Necesitas financiación?</b> Te ayudamos a conseguir tu hipoteca.</p>'
        f'<div style="display:flex;gap:12px;margin-top:34px"><span class="btn b1">Pedir visita · 665 288 919</span><span class="btn b2">propitae.es</span></div>'
        f'<div style="margin-top:38px;font-size:19px;font-weight:600">Wilson y Alexandra</div>'
        f'<div style="font-size:16px;color:#6e6e73;margin-top:3px">Tus asesores en Propitae · hola@propitae.es</div></div>'
        f'<div style="background:#f5f5f7;border-radius:30px;padding:24px;display:grid;grid-template-columns:1fr 1fr;gap:16px;height:560px">'
        f'<img class="ph" src="{equipo("wilson")}" alt="" style="border-radius:22px;object-position:center 20%">'
        f'<img class="ph" src="{equipo("alexandra")}" alt="" style="border-radius:22px;object-position:center 20%"></div></div>', 'Con el respaldo de Huspy')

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
