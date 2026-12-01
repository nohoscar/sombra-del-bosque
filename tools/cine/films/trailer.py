"""Trailer de Sombra del Bosque (~50 s, sin voces ni dialogo: solo imagen, musica y sonidos).
Usa las mismas tomas de las cinematicas, recortadas, y termina con el titulo.
Uso: python film.py trailer still|audio|render
"""
import math
import numpy as np
import engine as E
from engine import W, H
import menu_music
from films import n1, n2, n3, n4, n5, ending

sm = E.smooth


class Clip:
    """Un pedazo de otra toma: desde t0 durante dur segundos."""
    grain = 0.03

    def __init__(self, shot, t0, dur, fi=0.35, fo=0.35):
        self.shot, self.t0, self.dur, self.fade_in, self.fade_out = shot, t0, dur, fi, fo

    def frame(self, t):
        return self.shot.frame(min(self.t0 + t, self.shot.dur - 0.02))


class Texto:
    grain = 0.02

    def __init__(self, dur, lines, fi=0.8, fo=0.8):
        self.dur, self.lines, self.fade_in, self.fade_out = dur, lines, fi, fo

    def frame(self, t):
        f = np.zeros((H, W, 3), np.float32)
        a = sm((t - 0.5) / 0.9) * (1 - sm((t - (self.dur - 1.0)) / 0.8))
        for i, (txt, size, col) in enumerate(self.lines):
            E.put_text(f, txt, 250 + i * 54, size, a, True, col)
        return f


class Titulo:
    grain = 0.02

    def __init__(self, dur):
        self.dur, self.fade_in, self.fade_out = dur, 0.2, 1.2

    def frame(self, t):
        f = np.zeros((H, W, 3), np.float32)
        a = sm((t - 0.4) / 1.4)
        title = "SOMBRA DEL BOSQUE"
        shown = len(title) if t > 2.2 else int(max(0, t - 0.4) * 9)
        E.put_text(f, " ".join(title[:shown]), 232, 40, a, False, (226, 220, 206))
        E.put_text(f, "BETA JUGABLE AHORA", 318, 22, sm((t - 2.6) / 1.0) * 0.85, False, (217, 179, 106))
        E.put_text(f, "sombra-del-bosque.sbkoscar.workers.dev", 360, 18, sm((t - 3.2) / 1.0) * 0.7, False, (160, 158, 150))
        return f


N1, N2, N3, N4, N5 = n1.SHOTS[0], n2.SHOTS[0], n3.SHOTS[0], n4.SHOTS[0], n5.SHOTS[0]
PUERTA = ending.SHOTS[0]

CLIPS = [
    Texto(3.8, [("WILLOW CREEK  ·  1998", 30, (190, 190, 180))]),
    Clip(N1, 1.5, 5.0),
    Clip(N2, 8.6, 5.0),
    Clip(N3, 22.0, 5.5),
    Clip(N4, 10.0, 6.0),
    Clip(N5, 5.0, 7.5),
    Clip(PUERTA, 2.6, 5.5),
]
# Montaje rapido (cortes de 0.7 s) con el latido acelerando
MONT = [(N3, 25.9), (N2, 11.7), (N5, 12.5), (N4, 13.2), (N1, 7.0), (N3, 26.1), (N5, 14.5), (N4, 15.5)]
CLIPS += [Clip(s, t, 0.7, 0.05, 0.05) for s, t in MONT]
CLIPS += [Texto(2.6, [("Esta noche, nadie te va a buscar.", 28, (200, 190, 180))], 0.6, 0.6)]
CLIPS += [Titulo(7.0)]
SHOTS = CLIPS
SUBS = []
STILLS = [(1, 2.0), (2, 3.5), (3, 4.5), (4, 3.5), (5, 4.0), (6, 3.0), (7, 0.2), (len(CLIPS) - 1, 4.5)]


def _starts():
    out, s = [], 0.0
    for sh in CLIPS:
        out.append(s)
        s += sh.dur
    return out, s


def audio(mix, starts):
    S, total = _starts()
    iN1, iN2, iN3, iN4, iN5, iDoor = 1, 2, 3, 4, 5, 6
    mont0, mont1 = S[7], S[7 + len(MONT)]
    txt, title = S[7 + len(MONT)], S[-1]
    mix.ambience(0.1)
    mix.wind(0.09)
    mix.pad([(0, 0.0), (S[1], 0.05), (S[iN3], 0.08), (S[iN5], 0.12), (mont0, 0.18), (mont1, 0.2), (txt, 0.03), (title, 0.07), (total, 0.0)])
    # Melodia de campana (la de Tommy), cada vez mas sola
    tema = [(S[1] + 0.8, 440.0), (S[1] + 3.2, 523.25), (S[iN2] + 0.8, 659.25), (S[iN2] + 3.4, 587.33),
            (S[iN3] + 0.6, 440.0), (S[iN3] + 3.6, 392.0), (S[iN4] + 0.6, 440.0), (S[iN4] + 3.0, 523.25), (S[iN4] + 5.0, 659.25),
            (S[iDoor] + 0.4, 440.0), (S[iDoor] + 2.6, 523.25), (S[iDoor] + 4.4, 659.25), (title + 0.9, 220.0), (title + 1.0, 329.63)]
    for i, (t, f) in enumerate(tema):
        menu_music.bell(mix, t, f * 2, 0.05, 3.4, pan=-0.3 if i % 2 else 0.3)
    # Cada escena con lo suyo
    mix.steps([S[iN1] + 0.3 + k * 0.5 for k in range(9)], 0.09, 0.2, -0.6, -0.1)
    mix.crickets(S[iN2], S[iN2] + 3.8, 0.04)
    mix.fire(S[iN2] + 2.5, S[iN3], 0.10)
    mix.hit(S[iN2] + 3.15, 0.5, 44)                       # los ninos junto a la fogata
    mix.static(S[iN3] + 2.2, S[iN3] + 3.9, 0.08)
    mix.silence(S[iN3] + 3.7, S[iN3] + 4.0, 0.15)
    mix.hit(S[iN3] + 4.0, 0.6, 40)                        # la silueta en la ventana
    mix.whisper(1, S[iN4] + 1.0, 0.25, -0.7)
    mix.whisper(2, S[iN4] + 3.0, 0.25, 0.7)
    mix.hit(S[iN4] + 3.2, 0.5, 42)
    mix.heart(S[iN4] + 3.5, S[iN5], 0.04, 0.12, 60, 90)
    mix.steps([S[iN5] + 0.2 + k * 0.3 for k in range(24)], 0.12, 0.3, 0.5, -0.4, True)
    mix.heart(S[iN5], mont1, 0.12, 0.3, 90, 150)
    mix.tone(S[iDoor], S[iDoor] + 5.5, 330, 3, 0.02, 0.4)
    # Montaje: riser y un golpe por corte
    mix.riser(S[iDoor] + 3.0, mont0, 0.22, 250, 1600)
    for k in range(len(MONT)):
        mix.hit(mont0 + k * 0.7, 0.45, 50 + 3 * k)
    mix.silence(mont1, mont1 + 0.1, 0.0)
    mix.silence(txt, title, 0.04)
    mix.hit(title + 0.3, 0.8, 38)
    mix.sub(title, title + 3, 38, 0.18)
