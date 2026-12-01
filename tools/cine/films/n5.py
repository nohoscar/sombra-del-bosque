"""Antes de la Noche 5 (El Corazon): Alex corre por un bosque rojo que late; tres sombras lo siguen (voces c5_1 y c5_2)."""
import math
import cv2
import numpy as np
import engine as E
import figures as F
import mixlib
from scenelib import ForestShot, lerp, band
from engine import W, H

T0 = 0.8
V1, V2 = "c5_1", "c5_2"
D1, D2 = mixlib.voice_dur(V1), mixlib.voice_dur(V2)
T_TOMMY = 12.0
DUR = 16.4
HIT = 11.3
BPM0, BPM1, HEART_END = 70.0, 172.0, 11.2
DRIFT = 26.0
RUN = 1.5          # t acelerado de la carrera: un paso cada ~0.3 s


def beat_times(a, b, bpm0, bpm1):
    """Mismos tiempos que mix.heart (latido y medio latido a +0.19 s)."""
    out, t = [], a
    while t < b:
        u = (t - a) / max(1e-6, b - a)
        out.append(t)
        t += 60.0 / (bpm0 + (bpm1 - bpm0) * u)
    return out


BEATS = beat_times(0.0, HEART_END, BPM0, BPM1) + beat_times(T_TOMMY + 1.0, DUR, 150, 175)


def pulse(t):
    p = 0.0
    for b in BEATS:
        for dt, g in ((0.0, 1.0), (0.19, 0.6)):
            d = t - b - dt
            if 0 <= d < 0.6:
                p += g * math.exp(-d / 0.11)
    return min(1.0, p)


def slender_red(f, x, g, s, alpha, blur, t, ph):
    """Variante roja del Esbelto: alto, flaco, sin cara. Siempre borroso y apagado por la niebla."""
    x = x + 4 * math.sin(t * 0.9 + ph) + (3 if int(t * 8 + ph * 5) % 11 == 0 else 0)   # tiritar raro
    top = g - 230 * s
    pad = 90
    x0, x1 = int(max(0, x - pad)), int(min(W, x + pad))
    y0, y1 = int(max(0, top - 20)), int(min(H, g + 10))
    if x1 <= x0 or y1 <= y0:
        return
    lay = np.zeros((y1 - y0, x1 - x0), np.uint8)
    ox, oy = x0, y0
    P = lambda px, py: (int(px - ox), int(py - oy))
    body = np.array([P(x - 5 * s, top + 34 * s), P(x + 5 * s, top + 34 * s), P(x + 8 * s, g - 100 * s),
                     P(x + 4 * s, g), P(x - 4 * s, g), P(x - 8 * s, g - 100 * s)], np.int32)
    cv2.fillPoly(lay, [body], 255, cv2.LINE_AA)
    cv2.ellipse(lay, P(x, top + 18 * s), (int(6 * s), int(15 * s)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    sway = 5 * s * math.sin(t * 1.3 + ph)
    cv2.line(lay, P(x - 6 * s, top + 44 * s), P(x - 20 * s + sway, g - 55 * s), 255, max(1, int(3 * s)), cv2.LINE_AA)
    cv2.line(lay, P(x + 6 * s, top + 44 * s), P(x + 20 * s - sway, g - 55 * s), 255, max(1, int(3 * s)), cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), blur).astype(np.float32) / 255.0
    yy = np.arange(y0, y1, dtype=np.float32)[:, None]
    fadeY = np.clip((g - yy) / (90 * s) + 0.3, 0, 1)
    a = (lay * alpha * fadeY)[..., None]
    col = np.array((10, 1, 3), np.float32)
    f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - a) + col * a


class Corazon(ForestShot):
    dur = DUR
    seed = 210
    sky = ((30, 4, 8), (92, 18, 20))
    moon = None
    far_col = (50, 9, 12)
    mid_col = (26, 5, 8)
    near_col = (6, 1, 2)
    fog_col = (150, 40, 44)
    ground = ((60, 16, 18), (18, 4, 6))
    ground_y = 440
    flies = 0
    drift = DRIFT
    red = 0.5

    def setup(self):
        s = self.seed
        self.l1 = E.pines(W + int(DRIFT * DUR) + 40, 400, *self.layer_h[0], s + 1, self.layer_gap[0])
        self.l2 = E.pines(W + int(DRIFT * DUR * 2) + 40, 450, *self.layer_h[1], s + 2, self.layer_gap[1])
        self.l3 = E.pines(W + int(DRIFT * DUR * 5) + 40, 540, *self.layer_h[2], s + 3, self.layer_gap[2])
        sk = self.skyimg
        E.glow(sk, 760, 420, 380, (120, 40, 20), 0.5)       # resplandor del horizonte
        r = E.rng(3)
        self.embers = [(r.uniform(0, W), r.uniform(80, 520), r.uniform(10, 40), r.uniform(0, 6.28)) for _ in range(40)]
        self.fogx = E.noise(W, H, 215)

    def frame(self, t):
        p = pulse(t)
        self.far_col = tuple(np.array((50, 9, 12)) + p * np.array((70, 14, 16)))
        self.mid_col = tuple(np.array((26, 5, 8)) + p * np.array((46, 8, 10)))
        self.near_col = tuple(np.array((6, 1, 2)) + p * np.array((26, 3, 4)))
        self.cur_p = p
        return super().frame(t)

    def alex_x(self, t):
        return lerp(360, 520, E.smooth(t / 15.0))

    def actors(self, f, t):
        tr = t * RUN
        # las tres sombras, a distintas distancias, siempre borrosas
        ax = self.alex_x(t)
        hand = F.alex_back(f, ax, 500, 1.5, tr, walk=True)
        # linterna temblando
        tremble = 0.07 * math.sin(t * 23) + 0.05 * math.sin(t * 37)
        flick = 0.75 + 0.25 * math.sin(t * 31) * math.sin(t * 7.3)
        E.cone(f, hand[0] + 4, hand[1], 0.12 + tremble, 360, 0.17, (230, 190, 160), 0.6 * flick)
        E.glow(f, hand[0] + 5, hand[1], 26, (255, 210, 170), 0.8 * flick)

    def front(self, f, t):
        # las tres sombras, a distintas distancias, siempre borrosas (delante de los pinos, bajo la niebla)
        close = E.smooth(t / 14.0)
        ax = self.alex_x(t)
        slender_red(f, ax - lerp(290, 240, close), 452, 0.8, 0.55, 5.5, t, 0.0)
        slender_red(f, ax - lerp(200, 160, close), 478, 1.0, 0.55, 5.0, t, 2.1)
        slender_red(f, ax - lerp(115, 95, close), 500, 1.2, 0.5 + 0.15 * self.cur_p, 4.5, t, 4.2)
        # niebla roja que corre rapido
        for j, (yy, sp, al) in enumerate(((430, 70, 0.36), (505, 110, 0.4))):
            fog = np.roll(self.fogx, -int(t * sp) + j * 311, axis=1)
            fog = np.clip((fog - 0.3) * 1.8, 0, 1)
            E.paint(f, fog * band(yy, 36), self.fog_col, al)
        # cenizas rojas
        for (x, y, sp, ph) in self.embers:
            px = (x - t * sp * 6) % W
            py = y + math.sin(t * 1.5 + ph) * 8
            cv2.circle(f, (int(px), int(py)), 1, (230, 90, 60), -1, cv2.LINE_AA)
        # pulso rojo general (el bosque late)
        f += np.array((60, 6, 8), np.float32) * self.cur_p * 0.35
        # la puerta del amanecer: resplandor dorado pale, lejos al frente
        k = E.smooth((t - 6.5) / 7.0)
        if k > 0:
            dx, dy = 905, 415
            lay = np.zeros((H, W), np.float32)
            cv2.rectangle(lay, (dx - 8, dy - 46), (dx + 8, dy + 20), 1.0, -1, cv2.LINE_AA)
            lay = cv2.GaussianBlur(lay, (0, 0), 6)
            f += lay[..., None] * np.array((255, 225, 150), np.float32) * 1.1 * k
            E.glow(f, dx, dy - 10, int(60 + 150 * k), (255, 200, 120), 0.55 * k * (0.9 + 0.1 * math.sin(t * 3)))
        # bajon de luz en el golpe, antes de la voz de Tommy
        if HIT <= t < T_TOMMY:
            f *= 1 - 0.55 * E.smooth((t - HIT) / 0.1) * (1 - E.smooth((t - HIT - 0.45) / 0.3))

    def cam(self, t):
        k = E.smooth(t / 15.5)
        zoom = lerp(1.0, 1.5, k ** 1.1)
        cx = lerp(0.46, 0.62, k)
        cy = lerp(0.55, 0.68, k)
        sh = 0.0035 * (1 + k)
        return zoom, cx + sh * (math.sin(t * 17) + 0.6 * math.sin(t * 29)), cy + sh * math.sin(t * 21 + 1)


SHOTS = [Corazon()]
SUBS = [(T0, T0 + D1, "Tres sombras me siguen. O es una... repetida.\nYa no importa. Solo importa la puerta."),
        (T_TOMMY, T_TOMMY + D2 + 0.3, "No mires atrás, hermano.\nCorre.")]
STILLS = [(0, 1.5), (0, 5.0), (0, 9.5), (0, 13.5), (0, 15.5)]


def breaths(mix, a, b):
    """Respiracion agitada: rafagas de ruido filtrado, cada vez mas cortas."""
    t = a
    while t < b:
        u = (t - a) / (b - a)
        period = 0.75 - 0.32 * u
        n = int(period * 0.8 * mixlib.SR)
        tt = np.arange(n) / mixlib.SR
        env = np.sin(np.pi * np.minimum(1, tt / (period * 0.8))) ** 2
        sig = mixlib.band_noise(n, 500, 3200) * env
        mix.place(mix.fx, sig.astype(np.float32), t, 0.05 + 0.07 * u, 0.0)
        t += period


def audio(mix, starts):
    mix.ambience(0.04)
    mix.wind(0.16, 50, 600)
    mix.pad([(0, 0), (1.5, 0.07), (8, 0.12), (HIT, 0.16), (HIT + 0.05, 0), (T_TOMMY + 1, 0.05), (DUR, 0.1)],
            freqs=(49.0, 98.0, 116.54, 146.83, 185.0), gains=(1.0, 0.6, 0.5, 0.35, 0.25))
    mix.heart(0.0, HEART_END, 0.08, 0.34, BPM0, BPM1)
    mix.heart(T_TOMMY + 1.0, DUR, 0.1, 0.3, 150, 175)
    steps = [0.15 + 0.3 * k for k in range(60) if 0.15 + 0.3 * k < HIT - 0.1]
    mix.steps(steps, 0.12, 0.38, -0.1, 0.1, heavy=False)
    steps2 = [T_TOMMY + 0.9 + 0.3 * k for k in range(12) if T_TOMMY + 0.9 + 0.3 * k < DUR - 0.2]
    mix.steps(steps2, 0.2, 0.3, 0.0, 0.0)
    breaths(mix, 1.0, HIT - 0.2)
    mix.voice(V1, T0)
    mix.riser(7.5, HIT, 0.22, 200, 1700)
    mix.hit(HIT, 0.7, 40)
    mix.silence(HIT, T_TOMMY - 0.05, 0.0)
    # Tommy: susurro en el oido (pan) y con eco
    mix.voice(V2, T_TOMMY, 0.95, pan=0.8)
    mix.voice(V2, T_TOMMY + 0.30, 0.30, pan=-0.6)
    mix.voice(V2, T_TOMMY + 0.62, 0.15, pan=0.5)
    mix.whisper(1, 4.0, 0.12, -0.8)
    mix.whisper(3, 8.2, 0.14, 0.8)
    mix.sub(T_TOMMY + 2, DUR - 0.5, 36, 0.12)
