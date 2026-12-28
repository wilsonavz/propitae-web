#!/usr/bin/env python3
"""Música de fondo de los vídeos: hecha aquí, nota a nota, para no depender de derechos de nadie.
  python3 tools/redes/musica.py      rehace musica.m4a (la primera: piano eléctrico suave a 92 pulsos por minuto) y las
                                     otras cinco (PIEZAS, abajo). rodar.mjs las corta y las funde al final.
Cada vídeo lleva una distinta (redes.py, musica_del_dia). Para añadir otra: una línea más en PIEZAS."""
import pathlib, subprocess, sys, wave
import numpy as np

R, BPM = 48000, 92
T = 60 / BPM
ACORDES = [('F', [53, 57, 60, 64]), ('Am', [57, 60, 64, 67]), ('Dm', [50, 57, 60, 65]), ('C', [48, 55, 60, 64]),
           ('F', [53, 57, 60, 64]), ('G', [55, 59, 62, 67]), ('Am', [57, 60, 64, 69]), ('C', [48, 55, 64, 67])]
VUELTAS = 2
f = lambda m: 440 * 2 ** ((m - 69) / 12)


def tecla(m, dur, fuerza=1.0):
    t = np.arange(int(R * dur)) / R
    s = np.sin(2 * np.pi * f(m) * t) + .35 * np.sin(4 * np.pi * f(m) * t) * np.exp(-t * 6) + .12 * np.sin(6 * np.pi * f(m) * t) * np.exp(-t * 9)
    env = np.minimum(t / .008, 1) * np.exp(-t * 1.6) * np.minimum((dur - t) / .08, 1)
    return fuerza * s * env


def bajo(m, dur):
    t = np.arange(int(R * dur)) / R
    return np.sin(2 * np.pi * f(m) * t) * np.minimum(t / .02, 1) * np.exp(-t * 1.1) * np.minimum((dur - t) / .1, 1)


def pulso(dur=.09):
    t = np.arange(int(R * dur)) / R
    return np.sin(2 * np.pi * (110 * np.exp(-t * 30) + 48) * t) * np.exp(-t * 28)


def roce(dur=.05):
    rng = np.random.default_rng(7)
    r = rng.standard_normal(int(R * dur))
    return np.diff(r, prepend=0) * np.exp(-np.arange(len(r)) / R * 70)


compas = 4 * T
total = int(R * (compas * len(ACORDES) * VUELTAS + 2))
izq, der = np.zeros(total), np.zeros(total)


def pon(s, cuando, vol, pan=0.0):
    i = int(R * cuando)
    s = s[:total - i]
    izq[i:i + len(s)] += s * vol * (1 - max(pan, 0))
    der[i:i + len(s)] += s * vol * (1 + min(pan, 0))


for v in range(VUELTAS):
    for n, (_, notas) in enumerate(ACORDES):
        t0 = (v * len(ACORDES) + n) * compas
        for k, m in enumerate(notas):                       # el acorde, un poco arpegiado
            pon(tecla(m, compas * .98), t0 + k * .018, .16, (k - 1.5) * .18)
        for paso, k in enumerate([0, 2, 1, 3, 2, 1, 3, 2]):  # melodía de corcheas, una octava arriba
            pon(tecla(notas[k] + 12, T * .9, .8 if paso % 2 == 0 else .55), t0 + paso * T / 2, .10, .25 if paso % 2 else -.25)
        pon(bajo(notas[0] - 12, T * 1.9), t0, .30)
        pon(bajo(notas[0] - 12, T * 1.4), t0 + 2.5 * T, .22)
        for b in range(4):
            pon(pulso(), t0 + b * T, .34 if b in (0, 2) else .0)
            pon(roce(), t0 + b * T + T / 2, .05, .3)

AQUI = pathlib.Path(__file__).resolve().parent


def guarda(nombre, izq, der):
    mez = np.stack([izq, der], 1)
    mez = np.tanh(mez / np.abs(mez).max() * 1.1) * .8
    wav = AQUI / 'musica.wav'
    with wave.open(str(wav), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((mez * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-af', 'loudnorm=I=-18:TP=-2', '-ar', str(R), '-c:a', 'aac', '-b:a', '128k', str(AQUI / nombre)], check=True)
    wav.unlink()
    print(nombre, round(len(izq) / R, 1), 's')


# ---------------------------------------------------------------- las otras (28/12/2026: Wilson, «con la misma música de fondo, exactamente igual»)
def cuerda(m, dur, brillo=.5):
    """Cuerda pulsada (Karplus-Strong): suena a guitarra."""
    n, N = int(R * dur), max(2, int(R / f(m)))
    b = np.random.default_rng(m).uniform(-1, 1, N); b = brillo * b + (1 - brillo) * (b + np.roll(b, 1) + np.roll(b, 2)) / 3
    s = np.empty(n)
    for i in range(0, n, N):
        k = min(N, n - i); s[i:i + k] = b[:k]; b = .996 * .5 * (b + np.roll(b, 1))
    return s * np.minimum((dur - np.arange(n) / R) / .05, 1)


def colchon(m, dur):
    """Fondo largo, con dos voces un poco desafinadas."""
    t = np.arange(int(R * dur)) / R
    s = sum(np.sin(2 * np.pi * f(m) * d * t) + .3 * np.sin(4 * np.pi * f(m) * d * t) for d in (.997, 1.003))
    return .5 * s * np.minimum(t / .6, 1) * np.minimum((dur - t) / .5, 1)


def campana(m, dur):
    t = np.arange(int(R * dur)) / R
    return (np.sin(2 * np.pi * f(m) * t) + .5 * np.sin(2 * np.pi * f(m) * 2.76 * t) * np.exp(-t * 7)) * np.minimum(t / .003, 1) * np.exp(-t * 2.6) * np.minimum((dur - t) / .05, 1)


def palma(dur=.12):
    r = np.random.default_rng(3).standard_normal(int(R * dur))
    return (r - np.roll(r, 1)) * .5 * np.exp(-np.arange(len(r)) / R * 38)


# nombre: (pulsos por minuto, tiempos por compás, voz de la melodía, colchón, percusión, acordes, dibujo en corcheas)
PIEZAS = {
    'musica-2-guitarra.m4a': (100, 4, cuerda, 0, 'suave', [[52, 59, 64, 68], [57, 61, 64, 69], [49, 56, 61, 64], [47, 54, 59, 63]], [0, 2, 3, 1, 2, 3, 1, 2]),
    'musica-3-calma.m4a': (72, 4, tecla, .10, '', [[50, 57, 62, 66], [47, 54, 59, 62], [55, 59, 62, 67], [57, 61, 64, 69]], [3, None, 2, None, 1, 2, None, None]),
    'musica-4-paseo.m4a': (118, 4, cuerda, .04, 'palmas', [[48, 55, 60, 64], [55, 59, 62, 67], [57, 60, 64, 69], [53, 57, 60, 65]], [0, None, 3, 2, None, 3, 1, 2]),
    'musica-5-vals.m4a': (108, 3, campana, .06, '', [[55, 59, 62, 67], [52, 59, 64, 67], [48, 55, 60, 64], [50, 57, 62, 66]], [0, 2, 3, 2, 1, 2]),
    'musica-6-noche.m4a': (84, 4, campana, .08, 'suave', [[57, 60, 64, 67], [50, 57, 60, 65], [55, 59, 62, 65], [48, 55, 59, 64]], [None, 2, 3, None, 1, None, 3, 2]),
}


def compon(nombre, bpm, tiempos, voz, fondo, golpe, acordes, dibujo):
    p = 60 / bpm; comp = tiempos * p; vueltas = int(np.ceil(32 / (comp * len(acordes))))
    largo = int(R * (comp * len(acordes) * vueltas + 2)); L, D = np.zeros(largo), np.zeros(largo)

    def pon(s, cuando, vol, pan=0.0):
        i = int(R * cuando); s = s[:largo - i]
        L[i:i + len(s)] += s * vol * (1 - max(pan, 0)); D[i:i + len(s)] += s * vol * (1 + min(pan, 0))

    for n in range(vueltas * len(acordes)):
        notas, t0 = acordes[n % len(acordes)], n * comp
        for k, m in enumerate(notas):
            if fondo: pon(colchon(m, comp + .4), t0, fondo, (k - 1.5) * .25)
            if voz is not campana: pon(voz(m, comp * .95), t0 + k * .02, .10, (k - 1.5) * .2)
        subida = 12 if (n // len(acordes)) % 2 == 0 else 24 if voz is campana else 12
        for i, k in enumerate(dibujo):
            if k is not None: pon(voz(notas[k] + subida, p * 1.6), t0 + i * p / 2, .15 if i % 2 == 0 else .11, .3 if i % 2 else -.3)
        pon(bajo(notas[0] - 12, p * 1.8), t0, .26)
        if tiempos == 4: pon(bajo(notas[1] - 12 if notas[1] - notas[0] == 7 else notas[0] - 12, p * 1.4), t0 + 2 * p, .20)
        for b in range(tiempos if golpe else 0):
            if b % 2 == 0: pon(pulso(), t0 + b * p, .30)
            elif golpe == 'palmas': pon(palma(), t0 + b * p, .09)
            pon(roce(), t0 + b * p + p / 2, .04, .3)
    guarda(nombre, L, D)


if __name__ == '__main__':
    if '--solo-nuevas' not in sys.argv: guarda('musica.m4a', izq, der)
    for nombre, x in PIEZAS.items(): compon(nombre, *x)
