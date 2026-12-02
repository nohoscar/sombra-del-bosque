"""Acto 2, giro: Los doce. Los ninos del campamento rodean a Alex, lo protegen de 'ella' y uno le da la gorra de Tommy.
Dicen que el hombre alto 'es el que cuida'. Se juega al terminar la Noche 2."""
import math
import cv2
import numpy as np
import engine as E
import figures as F
import mixlib
from scenelib import lerp
from engine import W, H
from films.n2 import Campamento, cabin, tent, FIRE

V = {k: mixlib.voice_dur(k) for k in ("k_1", "k_2", "k_3", "a2_1", "a2_2")}
T_K1, T_A1, T_LL, T_K2, T_ESB, T_K3, T_A2 = 4.0, 10.6, 15.2, 17.8, 19.0, 24.0, 28.8
DUR = 38.0
N = 12
RING_C, RING_RX, RING_RY = (572, 470), 150, 22
ALEX_X = 300


def kid(f, x, y, s, a, sit=False, cap=False, t=0.0):
    """Silueta de nino con borde azul frio. 'y' es el piso."""
    if a <= 0.01:
        return
    lay = np.zeros_like(f)
    body = (58, 70, 98)
    head = (92, 108, 144)
    sway = math.sin(t * 1.6 + x * 0.05) * 1.5 * s
    hh = 34 if sit else 44
    cv2.rectangle(lay, (int(x - 8 * s), int(y - hh * s)), (int(x + 8 * s), int(y)), body, -1)
    cv2.rectangle(lay, (int(x - 11 * s), int(y - (hh + 30) * s)), (int(x + 11 * s), int(y - (hh - 2) * s)), (70, 84, 118), -1)
    cv2.circle(lay, (int(x + sway), int(y - (hh + 42) * s)), int(11 * s), head, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.9)
    m = np.clip(lay.max(axis=2, keepdims=True) / 255.0, 0, 1) * a
    f[:] = f * (1 - m) + lay * m
    E.glow(f, x, y - 50 * s, 46 * s, (120, 160, 230), 0.22 * a)
    # tinte naranja del lado de la fogata
    E.glow(f, x + (14 if x < FIRE[0] else -14) * s, y - 40 * s, 30 * s, (255, 140, 60), 0.10 * a)


def cap_icon(f, x, y, s, a):
    if a <= 0.01:
        return
    E.glow(f, x, y, 40 * s, (150, 190, 255), 0.5 * a)
    lay = np.zeros_like(f)
    cv2.ellipse(lay, (int(x), int(y)), (int(11 * s), int(8 * s)), 0, 180, 360, (140, 90, 50), -1, cv2.LINE_AA)
    cv2.rectangle(lay, (int(x - 13 * s), int(y)), (int(x + 18 * s), int(y + 3 * s)), (110, 70, 40), -1)
    m = np.clip(lay.max(axis=2, keepdims=True) / 255.0, 0, 1) * a
    f[:] = f * (1 - m) + lay * m


class Doce(Campamento):
    dur = DUR
    seed = 81
    drift = 1.5

    def alex_x(self, t):
        return ALEX_X

    def walking(self, t):
        return False

    def flick(self, t):
        v = 0.78 + 0.16 * math.sin(t * 13.0) + 0.10 * math.sin(t * 29.0 + 1.3) + 0.07 * math.sin(t * 5.1)
        out = 1.0 - E.smooth((t - 33.0) / 4.0) * 0.6
        return max(0.3, min(1.25, v)) * out

    def mid(self, f, t):
        cabin(f, 130, 250, 446, 56, 34, (26, 32, 44), (18, 22, 32))
        cabin(f, 790, 920, 448, 62, 36, (26, 32, 44), (18, 22, 32))
        tent(f, 468, 462, 42, 46, (36, 48, 64))
        tent(f, 676, 462, 44, 48, (36, 48, 64))
        self.fire(f, t)

    def kid_pos(self, i, t):
        th = i / N * 2 * math.pi + 0.3
        x = RING_C[0] + RING_RX * math.cos(th)
        y = RING_C[1] + RING_RY * math.sin(th)
        # se juntan cerca de Alex cuando llega ella
        huddle = E.smooth((t - T_LL) / 2.2)
        hx = 400 + (i % 6) * 36 + (i // 6) * 18
        hy = 484 + (i // 6) * 16
        return lerp(x, hx, huddle), lerp(y, hy, huddle)

    def actors(self, f, t):
        # Alex mira la fogata; la linterna baja
        hand = F.alex_back(f, ALEX_X, 490, 1.55, t, walk=False)
        E.cone(f, hand[0] + 4, hand[1], 0.18, 380, 0.14, (190, 196, 170), 0.3)
        E.glow(f, ALEX_X + 14, 440, 70, (255, 130, 50), 0.12 * self.flick(t))
        fade = 1.0 - E.smooth((t - 31.5) / 3.0)
        # el Esbelto, de lejos: ellos no se mueven
        if T_ESB <= t < T_ESB + 6.5:
            e = E.smooth((t - T_ESB) / 1.2) * (1 - E.smooth((t - T_ESB - 5.0) / 1.4))
            E.slender(f, 960, 470, 1.15, 0.5 * e)
        order = sorted(range(N), key=lambda i: self.kid_pos(i, t)[1])
        for i in order:
            t0 = 2.0 + i * 0.6
            a = min(1.0, max(0.0, (t - t0) / 0.5)) * fade * 0.95
            x, y = self.kid_pos(i, t)
            if i == 0:
                # el primero camina hacia Alex y le da la gorra
                walk = E.smooth((t - 22.5) / 2.6)
                x = lerp(x, ALEX_X + 44, walk)
                y = lerp(y, 492, walk)
            s = 0.8 + (y - 440) / 90.0
            kid(f, x, y, s, a, sit=(t < T_LL and i % 2 == 0), t=t)
            if i == 0 and t > 25.0:
                cap_icon(f, x + 12 * s, y - 38 * s, s, min(1.0, (t - 25.0) / 0.6) * fade)

    def cam(self, t):
        k = E.smooth(t / self.dur)
        return lerp(1.0, 1.1, k), lerp(0.5, 0.52, k), 0.55


SHOTS = [Doce()]
SUBS = [
    (T_K1, T_K1 + V["k_1"], "Niño: No tengas miedo. Él no nos hace daño.\nÉl es el que cuida."),
    (T_A1, T_A1 + V["a2_1"], "¿El que cuida?\n¿Hablan del hombre alto?"),
    (T_K2, T_K2 + V["k_2"], "Niño: Ella nos busca todas las noches.\nÉl nos esconde."),
    (T_K3, T_K3 + V["k_3"], "Niño: Toma. Es de tu hermano.\nTodavía está bien."),
    (T_A2, T_A2 + V["a2_2"], "La gorra de Tommy. Entonces sigue vivo.\nPero... ¿de quién nos esconden?"),
]
STILLS = [(0, 3.0), (0, 9.0), (0, 16.5), (0, 20.0), (0, 26.5), (0, 33.0)]


def audio(mix, starts):
    mix.ambience(0.16)
    mix.wind(0.1)
    mix.crickets(0, 12, 0.04)
    mix.fire(0, DUR, 0.1, 0.3)
    mix.pad([(0, 0), (4, 0.06), (14, 0.1), (22, 0.12), (30, 0.1), (DUR, 0)])
    mix.voice("k_1", T_K1, 0.9, pan=0.2)
    mix.voice("a2_1", T_A1)
    mix.voice("ll_1", T_LL, 0.55, pan=0.8)
    mix.riser(T_LL - 0.5, T_LL + 2.5, 0.12, 200, 900)
    mix.voice("k_2", T_K2, 0.9, pan=0.2)
    mix.hit(T_ESB + 0.2, 0.3, 40)
    mix.voice("k_3", T_K3, 0.9, pan=-0.1)
    mix.chime(26.0, 0.25) if hasattr(mix, "chime") else None
    mix.voice("a2_2", T_A2)
    mix.silence(DUR - 1.0, DUR, 0.0)
