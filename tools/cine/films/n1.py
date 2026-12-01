"""Antes de la Noche 1: Alex sigue las huellas hasta el borde del bosque (voz in_1)."""
import math
import cv2
import numpy as np
import engine as E
import figures as F
import mixlib
from scenelib import ForestShot, lerp
from engine import W, H

T0 = 0.9
VOICE = "in_1"
VD = mixlib.voice_dur(VOICE)


def foot(f, x, y, k, ky=None, dark=(9, 8, 9), rim=(46, 40, 38)):
    """Huella descalza que apunta a la derecha: talon, planta y cinco dedos. ky aplana la huella."""
    L = 10 * k
    r = 1.0 if ky is None else ky / k
    cv2.ellipse(f, (int(x - 0.55 * L), int(y)), (int(0.42 * L), int(0.36 * L * r)), 0, 0, 360, rim, -1, cv2.LINE_AA)
    cv2.ellipse(f, (int(x + 0.15 * L), int(y)), (int(0.62 * L), int(0.46 * L * r)), 0, 0, 360, rim, -1, cv2.LINE_AA)
    cv2.ellipse(f, (int(x - 0.55 * L), int(y)), (int(0.38 * L), int(0.32 * L * r)), 0, 0, 360, dark, -1, cv2.LINE_AA)
    cv2.ellipse(f, (int(x + 0.15 * L), int(y)), (int(0.58 * L), int(0.42 * L * r)), 0, 0, 360, dark, -1, cv2.LINE_AA)
    for j in range(5):
        a = -0.8 + j * 0.4
        cv2.circle(f, (int(x + 0.85 * L + math.cos(a) * 0.15 * L), int(y + math.sin(a) * 0.42 * L * r)), max(1, int(0.13 * L * r)), dark, -1, cv2.LINE_AA)


class Borde(ForestShot):
    dur = 10.5
    seed = 70
    ground = ((26, 30, 36), (9, 11, 14))
    flies = 8

    def setup(self):
        self.path = [(0.0, -70), (0.3, -70), (4.4, 400), (6.9, 400), (10.5, 760)]

    def alex_x(self, t):
        xs = [p[1] for p in self.path]
        ts = [p[0] for p in self.path]
        return float(np.interp(t, ts, xs))

    def walking(self, t):
        return t < 4.4 or t > 6.9

    def mid(self, f, t):
        # huellas chicas (Tommy) y largas (el otro) que entran al bosque
        for i in range(18):
            x = 20 + i * 52
            foot(f, x, 480 + (i % 2) * 15, 1.0)
        for i in range(6):
            foot(f, 90 + i * 168, 503, 3.3, 1.5)
        # letrero del parque
        cv2.rectangle(f, (516, 360), (524, 484), (28, 20, 14), -1, cv2.LINE_AA)
        cv2.rectangle(f, (470, 342), (572, 396), (58, 42, 26), -1, cv2.LINE_AA)
        cv2.rectangle(f, (470, 342), (572, 396), (24, 17, 10), 2, cv2.LINE_AA)
        for k, w in enumerate((70, 56, 64)):
            cv2.line(f, (484, 358 + k * 13), (484 + w, 358 + k * 13), (150, 130, 96), 2, cv2.LINE_AA)
        cv2.line(f, (480, 348), (566, 390), (110, 20, 18), 3, cv2.LINE_AA)   # tachado

    def actors(self, f, t):
        x = self.alex_x(t)
        walk = self.walking(t)
        hand = F.alex_back(f, x, 490, 1.55, t, walk=walk)
        # la linterna se levanta hacia el letrero mientras se detiene
        up = E.smooth((t - 4.6) / 0.8) * (1 - E.smooth((t - 6.2) / 0.8))
        ang = -0.28 * up + 0.03 * math.sin(t * 11) * (1 if walk else 0.3)
        # al entrar al bosque la luz se apaga poco a poco
        on = 1.0 - E.smooth((t - 9.0) / 1.2)
        E.cone(f, hand[0] + 4, hand[1], ang, 470, 0.17, (200, 205, 170), 0.8 * on)
        E.glow(f, hand[0] + 6, hand[1], 30, (230, 230, 190), 0.8 * on)

    def cam(self, t):
        k = E.smooth(t / self.dur)
        return lerp(1.0, 1.1, k), lerp(0.42, 0.58, k), 0.58


SHOTS = [Borde()]
SUBS = [(T0, T0 + VD, "Seguí sus huellas hasta donde empiezan los pinos.\nNo le avisé a nadie. ¿Quién me iba a creer?")]
STILLS = [(0, 2.5), (0, 5.6), (0, 9.0)]


def audio(mix, starts):
    mix.ambience(0.2)
    mix.wind(0.15)
    mix.crickets(0, 7, 0.05)
    mix.pad([(0, 0), (2, 0.05), (6, 0.08), (9.5, 0.16), (10.5, 0)])
    walk1 = [0.6 + k * 0.45 for k in range(9) if 0.6 + k * 0.45 < 4.4]
    walk2 = [7.0 + k * 0.45 for k in range(7) if 7.0 + k * 0.45 < 10.2]
    mix.steps(walk1, 0.1, 0.32, -0.9, -0.1)
    mix.steps(walk2, 0.34, 0.2, 0.0, 0.7)
    mix.voice(VOICE, T0)
    mix.whisper(2, 8.6, 0.28, 0.6)
    mix.sub(8.5, 10.3, 38, 0.18)
