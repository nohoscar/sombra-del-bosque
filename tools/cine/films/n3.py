"""Antes de la Noche 3: la estacion de guardabosques, la luz roja y la radio de Miller (voces c3_1 y c3_2)."""
import math
import cv2
import numpy as np
import engine as E
import figures as F
import mixlib
from scenelib import ForestShot, lerp, band
from engine import W, H

T1 = 0.8                       # voz de Alex
V1, V2 = "c3_1", "c3_2"
D1, D2 = mixlib.voice_dur(V1), mixlib.voice_dur(V2)
T2 = T1 + D1 + 0.6             # voz de la radio
RADIO_ON = T2 - 0.4            # la luz roja se queda fija
T_SIL = T2 + D2 + 0.4          # silueta: 3 cuadros
TOWER = (900, 452)
LIGHT = (900, 126)
WIN = (710, 350, 782, 428)     # ventana iluminada
DUR = 27.5


def red_on(t):
    if t >= RADIO_ON:
        return True
    return t >= 0.6 and ((t - 0.6) % 1.2) < 0.42


def blink_times():
    out, k = [], 0
    while 0.6 + k * 1.2 < RADIO_ON:
        out.append(0.6 + k * 1.2)
        k += 1
    return out


class Estacion(ForestShot):
    dur = DUR
    seed = 90
    fade_out = 1.0
    ground = ((24, 28, 36), (8, 10, 14))
    flies = 4
    drift = 2.5
    fog_col = (70, 80, 106)

    def setup(self):
        self.rfog = E.noise(W, H, 93)

    def alex_x(self, t):
        return float(np.interp(t, [0, 0.4, 14.0], [-70, -70, 330]))

    def walking(self, t):
        return 0.4 < t < 14.0

    def win_light(self, t):
        v = 0.62 + 0.22 * math.sin(t * 9.0) + 0.16 * math.sin(t * 23.0 + 1.0)
        if math.sin(t * 2.7) > 0.88:
            v *= 0.35
        return max(0.12, min(1.0, v))

    # --------------------------------------------------------------- estacion
    def mid(self, f, t):
        self.tower(f)
        self.cabin(f, t)

    def tower(self, f):
        x, base = TOWER
        top = LIGHT[1] + 6
        col, hi = (16, 18, 26), (36, 40, 54)
        for sg in (-1, 1):
            cv2.line(f, (x + sg * 28, base), (x + sg * 5, top), col, 5, cv2.LINE_AA)
        n = 9
        for i in range(n):
            y0 = lerp(base, top, i / n)
            y1 = lerp(base, top, (i + 1) / n)
            w0, w1 = lerp(28, 5, i / n), lerp(28, 5, (i + 1) / n)
            cv2.line(f, (int(x - w0), int(y0)), (int(x + w1), int(y1)), col, 2, cv2.LINE_AA)
            cv2.line(f, (int(x + w0), int(y0)), (int(x - w1), int(y1)), col, 2, cv2.LINE_AA)
            cv2.line(f, (int(x - w1), int(y1)), (int(x + w1), int(y1)), col, 2, cv2.LINE_AA)
        cv2.line(f, (x, top), (x, top - 30), col, 3, cv2.LINE_AA)       # mastil
        cv2.line(f, (x - 14, top - 18), (x + 14, top - 18), col, 2, cv2.LINE_AA)
        cv2.line(f, (x - 9, top - 28), (x + 9, top - 28), col, 2, cv2.LINE_AA)
        cv2.line(f, (x - 28, base), (x - 28, base), hi, 1)

    def cabin(self, f, t):
        x0, x1, base, top = 500, 820, 452, 340
        wall, roof, log = (30, 24, 22), (16, 15, 20), (20, 16, 15)
        cv2.rectangle(f, (x0, top), (x1, base), wall, -1, cv2.LINE_AA)
        for y in range(top + 8, base, 14):          # troncos
            cv2.line(f, (x0, y), (x1, y), log, 2, cv2.LINE_AA)
            cv2.line(f, (x0, y - 3), (x1, y - 3), (44, 36, 32), 1, cv2.LINE_AA)
        for y in range(top, base, 14):
            cv2.circle(f, (x0, y + 6), 6, (44, 36, 30), -1, cv2.LINE_AA)
            cv2.circle(f, (x1, y + 6), 6, (44, 36, 30), -1, cv2.LINE_AA)
        roof_pts = np.array([(x0 - 22, top + 4), ((x0 + x1) // 2, 268), (x1 + 22, top + 4)], np.int32)
        cv2.fillPoly(f, [roof_pts], roof, lineType=cv2.LINE_AA)
        cv2.line(f, (x0 - 22, top + 4), ((x0 + x1) // 2, 268), (46, 46, 62), 2, cv2.LINE_AA)
        cv2.rectangle(f, (770, 262), (792, 312), (22, 20, 26), -1, cv2.LINE_AA)   # chimenea
        # puerta
        cv2.rectangle(f, (618, 372), (676, base), (8, 7, 8), -1, cv2.LINE_AA)
        cv2.rectangle(f, (618, 372), (676, base), (40, 32, 28), 2, cv2.LINE_AA)
        # ventana rota (oscura)
        self.broken(f, 530, 356, 598, 424)
        # ventana con luz tenue que parpadea
        x, y, xx, yy = WIN
        fl = self.win_light(t)
        cv2.rectangle(f, (x, y), (xx, yy), (int(150 * fl), int(108 * fl), int(60 * fl)), -1)
        self.silhouette(f, t)
        cv2.rectangle(f, (x - 3, y - 3), (xx + 3, yy + 3), (14, 11, 10), 5, cv2.LINE_AA)
        cv2.line(f, ((x + xx) // 2, y), ((x + xx) // 2, yy), (14, 11, 10), 3, cv2.LINE_AA)
        cv2.line(f, (x, (y + yy) // 2), (int(xx - 22), (y + yy) // 2 + 2), (14, 11, 10), 3, cv2.LINE_AA)
        # vidrio roto en una esquina
        cv2.fillPoly(f, [np.array([(xx - 26, y), (xx, y), (xx, y + 30)], np.int32)], (10, 8, 8), lineType=cv2.LINE_AA)
        E.glow(f, (x + xx) / 2, (y + yy) / 2, 140, (255, 170, 80), 0.32 * fl)
        # umbral
        cv2.rectangle(f, (x0 - 10, base - 4), (x1 + 10, base + 6), (12, 11, 14), -1, cv2.LINE_AA)

    def broken(self, f, x0, y0, x1, y1):
        cv2.rectangle(f, (x0, y0), (x1, y1), (4, 5, 8), -1)
        for pts in (((x0, y0), (x0 + 22, y0), (x0, y0 + 30)), ((x1, y1), (x1 - 26, y1), (x1, y1 - 18)),
                    ((x1, y0), (x1 - 12, y0), (x1, y0 + 14))):
            cv2.fillPoly(f, [np.array(pts, np.int32)], (60, 74, 98), lineType=cv2.LINE_AA)
        cv2.line(f, ((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1), (14, 11, 10), 3, cv2.LINE_AA)
        cv2.rectangle(f, (x0 - 3, y0 - 3), (x1 + 3, y1 + 3), (14, 11, 10), 5, cv2.LINE_AA)

    def silhouette(self, f, t):
        if not (T_SIL <= t < T_SIL + 3 / 24 - 1e-6):
            return
        x, y, xx, yy = WIN
        lay = np.zeros(f.shape, np.float32)
        E.slender(lay, (x + xx) / 2 - 11, 612, 1.1, 1.0)
        m = np.clip(lay.max(axis=2) / 124.0, 0, 1)
        clip = np.zeros_like(m)
        clip[y:yy, x:xx] = 1
        a = (m * clip * 0.93)[..., None]
        f[:] = f * (1 - a) + np.array((6, 6, 10), np.float32) * a

    # --------------------------------------------------------------- Alex
    def actors(self, f, t):
        x = self.alex_x(t)
        walk = self.walking(t)
        hand = F.alex_back(f, x, 490, 1.55, t, walk=walk)
        up = E.smooth((t - 14.0) / 1.2)
        ang = -0.10 * up + 0.03 * math.sin(t * 11) * (1 if walk else 0.3)
        E.cone(f, hand[0] + 4, hand[1], ang, 430, 0.16, (190, 196, 170), 0.55)
        E.glow(f, hand[0] + 6, hand[1], 26, (230, 230, 190), 0.6)

    def front(self, f, t):
        # luz roja de la antena: el rojo tine la niebla alrededor
        if red_on(t):
            k = 1.0 if t < RADIO_ON else 1.15
            E.glow(f, LIGHT[0], LIGHT[1], 12, (255, 40, 30), 1.2 * k)
            E.glow(f, LIGHT[0], LIGHT[1], 70, (255, 30, 20), 0.55 * k)
            E.glow(f, LIGHT[0], LIGHT[1], 230, (190, 20, 18), 0.32 * k)
            xs = np.arange(W, dtype=np.float32)[None, :]
            ys = np.arange(H, dtype=np.float32)[:, None]
            near = np.exp(-(((xs - LIGHT[0]) / 260.0) ** 2 + ((ys - 400) / 150.0) ** 2))
            fog = np.roll(self.rfog, int(t * 14), axis=1) * near
            f += fog[..., None] * np.array((170, 14, 14), np.float32) * 0.55 * k
        else:
            E.glow(f, LIGHT[0], LIGHT[1], 5, (60, 8, 8), 0.5)

    def cam(self, t):
        k = E.smooth(t / self.dur)
        return lerp(1.0, 1.15, k), lerp(0.45, 0.62, k), 0.57


SHOTS = [Estacion()]
SUBS = [
    (T1, T1 + D1, "Entre los pinos apareció la vieja estación de guardabosques. Las ventanas rotas.\n"
                  "La antena. La radio llevaba años muda... pero había una luz roja parpadeando."),
    (T2, T2 + D2, "Base... responda. Base... no es un animal.\nEstá en la habitación."),
]
STILLS = [(0, 3.0), (0, 10.0), (0, 17.5), (0, 24.5), (0, T_SIL + 0.04)]


def blip(mix, at, gain=0.05, f=1250):
    n = int(0.14 * mixlib.SR)
    tt = np.arange(n) / mixlib.SR
    sig = np.sin(2 * math.pi * f * tt) * np.exp(-tt / 0.05) * np.minimum(1, tt / 0.004)
    mix.place(mix.fx, sig.astype(np.float32), at, gain, 0.4)


def audio(mix, starts):
    mix.ambience(0.16)
    mix.wind(0.16)
    mix.crickets(0, 9.0, 0.04)
    mix.pad([(0, 0), (3, 0.05), (12, 0.09), (20, 0.13), (25.5, 0.1), (27.5, 0)])
    walk = [0.5 + k * 0.45 for k in range(40) if 0.5 + k * 0.45 < 14.0]
    mix.steps(walk, 0.1, 0.3, -0.9, 0.0)
    for b in blink_times():
        blip(mix, b)
    mix.voice(V1, T1)
    # la estatica sube antes de la voz de la radio
    mix.static(T2 - 2.0, T_SIL - 0.4, 0.03)
    mix.static(T2 - 1.0, T_SIL - 0.4, 0.04)
    mix.static(T2 - 0.4, T_SIL - 0.4, 0.05)
    mix.voice(V2, T2, 1.0, fx="radio")
    mix.silence(T_SIL - 0.5, T_SIL + 0.05, 0.0)
    mix.hit(T_SIL + 0.02, 0.6, 44)
