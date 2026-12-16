#!/usr/bin/env python3
"""Música de fondo de los vídeos: hecha aquí, nota a nota, para no depender de derechos de nadie.
  python3 tools/redes/musica.py      rehace tools/redes/musica.m4a (48 s; rodar.mjs la corta y la funde al final)
Piano eléctrico suave, bajo y un pulso ligero, a 92 pulsos por minuto. Para cambiarla: acordes y tempo, abajo."""
import pathlib, subprocess, wave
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

mez = np.stack([izq, der], 1)
mez = np.tanh(mez / np.abs(mez).max() * 1.1) * .8
aqui = pathlib.Path(__file__).resolve().parent
wav = aqui / 'musica.wav'
with wave.open(str(wav), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
    w.writeframes((mez * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-c:a', 'aac', '-b:a', '128k', str(aqui / 'musica.m4a')], check=True)
wav.unlink()
print('musica.m4a', round(total / R, 1), 's')
