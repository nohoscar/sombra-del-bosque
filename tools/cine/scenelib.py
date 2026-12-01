"""Escenas y utilidades comunes de las cinematicas: bosque con capas, niebla, luciernagas, camara.

Cada pelicula (films/xxx.py) usa ForestShot y sobreescribe los ganchos:
  back(f, t)   detras de los pinos medios (casas lejanas, antena...)
  mid(f, t)    sobre el suelo, antes de los personajes (arco, fogata, piedras...)
  actors(f, t) personajes
  front(f, t)  encima de todo, bajo la camara (luz, polvo)
  cam(t)       (zoom, cx, cy)
"""
import math
import numpy as np
import cv2
import engine as E
from engine import W, H, FPS

_x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
EDGE = np.clip((np.abs(_x - 0.5) - 0.30) / 0.10, 0, 1)


def lerp(a, b, k):
    return a + (b - a) * k


def band(y0, sigma):
    return np.exp(-((np.arange(H)[:, None] - y0) / sigma) ** 2)


class ForestShot:
    dur = 8.0
    fade_in = 0.6
    fade_out = 0.6
    sky = ((5, 6, 16), (16, 20, 38))
    moon = (150, 90, 160)          # x, y, resplandor
    moon_col = (90, 110, 160)
    far_col = (11, 15, 30)
    mid_col = (7, 9, 18)
    near_col = (2, 3, 6)
    fog_col = (66, 78, 106)
    ground = ((20, 25, 34), (7, 9, 13))
    ground_y = 440
    flies = 12
    fly_area = (80, 300, 960, 520)
    seed = 50
    drift = 4.0
    red = 0.0
    layer_h = ((140, 240), (200, 330), (330, 470))   # alturas de pinos: lejos, medios, cercanos
    layer_gap = (40, 90, 220)
    use_edge = True

    def __init__(self):
        s = self.seed
        self.skyimg = E.vgrad(*self.sky)
        self.l1 = E.pines(W + 400, 400, *self.layer_h[0], s + 1, self.layer_gap[0])
        self.l2 = E.pines(W + 400, 450, *self.layer_h[1], s + 2, self.layer_gap[1])
        self.l3 = E.pines(W + 400, 540, *self.layer_h[2], s + 3, self.layer_gap[2])
        self.fog = E.noise(W, H, s + 11)
        self.fog_b = E.noise(W, H, s + 12)
        r = E.rng(s)
        self.stars = [(r.uniform(0, W), r.uniform(0, H * 0.45), r.uniform(0.3, 1)) for _ in range(70)]
        self.fl = E.Fireflies(self.flies, s + 5, self.fly_area) if self.flies else None
        self.setup()

    # ---- ganchos
    def setup(self): pass
    def back(self, f, t): pass
    def mid(self, f, t): pass
    def actors(self, f, t): pass
    def front(self, f, t): pass
    def cam(self, t):
        k = E.smooth(t / self.dur)
        return lerp(1.0, 1.08, k), 0.5, 0.55

    def frame(self, t):
        f = self.skyimg.copy()
        for (x, y, b) in self.stars:
            tw = 0.6 + 0.4 * math.sin(t * 2 + x)
            cv2.circle(f, (int(x), int(y)), 1, (200 * b * tw + 40,) * 3, -1, cv2.LINE_AA)
        if self.moon:
            mx, my, mg = self.moon
            E.glow(f, mx, my, mg, self.moon_col, 0.4)
            cv2.circle(f, (int(mx), int(my)), 28, (226, 230, 214), -1, cv2.LINE_AA)
        off = int(t * self.drift)
        E.paint(f, self.l1[:, off:off + W], self.far_col)
        E.paint(f, np.roll(self.fog, int(t * 16), axis=1) * band(self.ground_y - 30, 80), self.fog_col, 0.55)
        self.back(f, t)
        E.paint(f, self.l2[:, off * 2:off * 2 + W], self.mid_col)
        f[self.ground_y:] = E.vgrad(self.ground[0], self.ground[1], W, H - self.ground_y)
        self.mid(f, t)
        self.actors(f, t)
        E.paint(f, np.roll(self.fog_b, -int(t * 26), axis=1) * band(self.ground_y + 50, 50), self.fog_col, 0.45)
        near = self.l3[:, off * 5:off * 5 + W]
        E.paint(f, near * EDGE if self.use_edge else near, self.near_col)
        if self.fl:
            self.fl.draw(f, t)
        self.front(f, t)
        if self.red:
            f += np.array((70, 4, 6), np.float32) * self.red * (0.7 + 0.3 * math.sin(t * 6))
        z, cx, cy = self.cam(t)
        return E.camera(f, zoom=z, cx=cx, cy=cy)


def make_fades(shot, t):
    return E.smooth(t / max(1e-3, shot.fade_in)) * (1 - E.smooth((t - (shot.dur - shot.fade_out)) / max(1e-3, shot.fade_out)))
