"""Apertura de Sombra del Bosque (video con su propio motor).

Sigue la narracion que ya existe (op_1, op_2, op_3):
  1. La casa de noche, ventana de Tommy encendida.
  2. Alex camina junto al bosque. Algo alto, quieto, entre los pinos.
  3. La casa a oscuras. La ventana de Tommy se abre.

Uso (desde tools/cine):
  python opening.py still    -> cuadros de prueba en out/still_*.png
  python audio.py                -> out/apertura.wav (primero)
  python opening.py render       -> out/apertura_576.mp4, _720.mp4, _1080.mp4 (con audio)
  python opening.py render 576   -> solo esa calidad
"""
import math
import os
import sys
import numpy as np
import cv2
import engine as E
from engine import W, H, FPS

OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)

_x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
EDGE = np.clip((np.abs(_x - 0.5) - 0.30) / 0.10, 0, 1)
VOICE_AT = 0.9   # segundo (dentro de cada toma) en que empieza la voz


def lerp(a, b, k):
    return a + (b - a) * k


def band(y0, sigma):
    return np.exp(-((np.arange(H)[:, None] - y0) / sigma) ** 2)


# ------------------------------------------------------------------ tomas 1 y 3: la casa
class ShotHouse:
    def __init__(self, lit, dur, caption):
        self.lit, self.dur, self.cap = lit, dur, caption
        self.sky = E.vgrad((6, 8, 22), (26, 32, 60))
        r = E.rng(5)
        self.stars = [(r.uniform(0, W), r.uniform(0, H * 0.5), r.uniform(0.3, 1)) for _ in range(90)]
        self.far = E.pines(W + 200, 440, 120, 210, 11, 34)
        self.mid = E.pines(W + 200, 470, 170, 300, 12, 52)
        self.near = E.pines(W + 200, 600, 330, 520, 13, 150)
        self.fog1 = E.noise(W, H, 21)
        self.fog2 = E.noise(W, H, 22)
        self.flies = E.Fireflies(14 if lit else 5, 3, (120, 330, 900, 520))

    def frame(self, t):
        f = self.sky.copy()
        for (x, y, b) in self.stars:
            tw = 0.6 + 0.4 * math.sin(t * 2 + x)
            cv2.circle(f, (int(x), int(y)), 1, (200 * b * tw + 40,) * 3, -1, cv2.LINE_AA)
        E.glow(f, 800, 110, 150, (120, 140, 190), 0.5)
        cv2.circle(f, (800, 110), 30, (226, 230, 214), -1, cv2.LINE_AA)
        off = int(t * 3)
        E.paint(f, self.far[:, off:off + W], (14, 20, 40))
        E.paint(f, np.roll(self.fog1, int(t * 14), axis=1) * band(430, 70), (70, 82, 110), 0.55)
        E.paint(f, self.mid[:, off * 2:off * 2 + W], (9, 12, 26))
        f[440:] = E.vgrad((12, 15, 24), (5, 6, 10), W, H - 440)
        hx, hy = 360, 440
        cv2.rectangle(f, (hx, hy - 150), (hx + 330, hy), (20, 22, 32), -1, cv2.LINE_AA)
        roof = np.array([(hx - 24, hy - 150), (hx + 165, hy - 232), (hx + 354, hy - 150)], np.int32)
        cv2.fillPoly(f, [roof], (13, 14, 22), lineType=cv2.LINE_AA)
        cv2.rectangle(f, (hx + 250, hy - 260), (hx + 280, hy - 190), (16, 17, 26), -1, cv2.LINE_AA)
        wx, wy = hx + 70, hy - 112
        if self.lit:
            fl = 0.9 + 0.1 * math.sin(t * 9) + (0.15 if (int(t * 6) % 11 == 0) else 0)
            cv2.rectangle(f, (wx, wy), (wx + 54, wy + 60), tuple(c * fl for c in (255, 196, 108)), -1, cv2.LINE_AA)
            cv2.line(f, (wx + 27, wy), (wx + 27, wy + 60), (30, 20, 12), 3, cv2.LINE_AA)
            cv2.line(f, (wx, wy + 30), (wx + 54, wy + 30), (30, 20, 12), 3, cv2.LINE_AA)
            E.glow(f, wx + 27, wy + 30, 190, (255, 170, 80), 0.55 * fl)
        else:
            self._open_window(f, wx, wy, t)
        cv2.rectangle(f, (hx + 210, hy - 112), (hx + 264, hy - 52), (9, 11, 18), -1, cv2.LINE_AA)
        cv2.rectangle(f, (hx + 138, hy - 80), (hx + 190, hy), (10, 9, 12), -1, cv2.LINE_AA)
        E.glow(f, 700, 290, 220, (60, 75, 120), 0.22)
        E.paint(f, np.roll(self.fog2, -int(t * 22), axis=1) * band(500, 55), (60, 72, 100), 0.5)
        E.paint(f, self.near[:, off * 4:off * 4 + W] * EDGE, (3, 4, 8))
        self.flies.draw(f, t)
        k = E.smooth(t / self.dur)
        if self.lit:
            return E.camera(f, zoom=lerp(1.0, 1.26, k), cx=lerp(0.5, 0.49, k), cy=lerp(0.5, 0.56, k))
        return E.camera(f, zoom=lerp(1.05, 1.55, k ** 1.4), cx=lerp(0.5, 0.45, k), cy=lerp(0.52, 0.6, k))

    def _open_window(self, f, wx, wy, t):
        """Ventana a oscuras. En 7.2 s se abre sola y la cortina sale al aire."""
        p = E.smooth((t - 7.2) / 0.9)
        cv2.rectangle(f, (wx - 4, wy - 4), (wx + 58, wy + 64), (14, 12, 12), -1, cv2.LINE_AA)
        cv2.rectangle(f, (wx, wy), (wx + 54, wy + 60), (4, 5, 9), -1, cv2.LINE_AA)
        sway = math.sin(t * 2.2) * 2
        # cortina dentro del cuarto
        cv2.rectangle(f, (wx + 6, wy + 2), (int(wx + 22 + sway), wy + 58), (46, 50, 66), -1, cv2.LINE_AA)
        sw = 27 * (1 - p)
        if sw > 1:
            for sx in (wx, wx + 54 - sw):
                cv2.rectangle(f, (int(sx), wy), (int(sx + sw), wy + 60), (26, 34, 52), -1, cv2.LINE_AA)
                cv2.rectangle(f, (int(sx), wy), (int(sx + sw), wy + 60), (14, 12, 12), 2, cv2.LINE_AA)
            E.glow(f, wx + 27, wy + 30, 60, (80, 100, 150), 0.18)
        if p > 0.02:
            out = 17 * p * (1 + 0.35 * math.sin(t * 5.5))
            bump = math.sin(t * 7 + 1) * 5 * p
            pts = np.array([(wx + 8, wy + 1), (wx + 40, wy + 1), (wx + 44 + out * 1.3, wy + 26 + bump),
                            (wx + 34 + out * 1.7, wy + 62 + bump * 1.5), (wx + 18 + out * 0.7, wy + 56)], np.int32)
            cv2.fillPoly(f, [pts], (84, 88, 108), lineType=cv2.LINE_AA)
            cv2.polylines(f, [pts], True, (60, 64, 82), 1, cv2.LINE_AA)

    def caption(self, f, t):
        a0 = VOICE_AT
        a = E.smooth((t - a0) / 0.6) * (1 - E.smooth((t - (self.dur - 0.9)) / 0.6))
        E.put_text(f, self.cap, 74, 24, a, True)
        if self.lit:
            E.put_text(f, "Martes, 11:48 p.m.", 438, 28, E.smooth((t - 0.3) / 0.7) * (1 - E.smooth((t - 2.6) / 0.6)), True)


# ------------------------------------------------------------------ toma 2: el bosque
class ShotWalk:
    dur = 11.6
    CAP = "Al pasar junto al bosque, senti que algo me miraba.\nAlgo alto. Quieto."
    SL_IN, SL_OUT = 6.7, 9.2      # el Esbelto aparece con "Algo alto" y se va con "Quieto"

    def __init__(self):
        self.sky = E.vgrad((5, 6, 16), (16, 20, 38))
        self.l1 = E.pines(W + 320, 400, 140, 240, 51, 40)
        self.l2 = E.pines(W + 320, 450, 200, 330, 52, 90)
        self.l3 = E.pines(W + 320, 540, 330, 470, 53, 220)
        self.fog = E.noise(W, H, 61)
        self.fog_b = E.noise(W, H, 62)
        self.flies = E.Fireflies(12, 9, (80, 300, 960, 520))

    def slender_alpha(self, t):
        if t < self.SL_IN or t >= self.SL_OUT:
            return 0.0
        a = E.smooth((t - self.SL_IN) / 0.7) * 0.5
        return a * (0.88 + 0.12 * math.sin(t * 23))

    def beam_on(self, t):
        if 8.9 < t < 9.55:
            return 0.0 if int(t * 30) % 3 else 0.35
        return 1.0

    def frame(self, t):
        f = self.sky.copy()
        E.glow(f, 150, 90, 160, (90, 110, 160), 0.35)
        off = int(t * 4)
        E.paint(f, self.l1[:, off:off + W], (11, 15, 30))
        E.paint(f, np.roll(self.fog, int(t * 16), axis=1) * band(410, 80), (66, 78, 106), 0.55)
        E.paint(f, self.l2[:, off * 2:off * 2 + W], (7, 9, 18))
        f[440:] = E.vgrad((20, 25, 34), (7, 9, 13), W, H - 440)
        sa = self.slender_alpha(t)
        if sa > 0:
            E.slender(f, 790, 452, 0.95, sa)
        walking = t < 6.2
        ax = lerp(-60, 430, E.smooth((t - 0.2) / 6.0))
        hand = E.alex_back(f, ax, 490, 1.55, t, walk=walking)
        swing = 0.0 if walking else 0.05 * math.sin(t * 1.5)
        on = self.beam_on(t)
        beam = 0.04 * math.sin(t * 13) * (1 if walking else 0.3) + swing
        E.cone(f, hand[0] + 4, hand[1], beam, 520, 0.17, (200, 205, 170), 0.8 * on)
        E.glow(f, hand[0] + 6, hand[1], 34, (230, 230, 190), 0.8 * on)
        E.paint(f, np.roll(self.fog_b, -int(t * 26), axis=1) * band(490, 50), (58, 70, 96), 0.45)
        E.paint(f, self.l3[:, off * 5:off * 5 + W] * EDGE, (2, 3, 6))
        self.flies.draw(f, t)
        k = E.smooth(t / self.dur)
        return E.camera(f, zoom=lerp(1.0, 1.1, k), cx=lerp(0.4, 0.55, k), cy=0.55)

    def caption(self, f, t):
        a = E.smooth((t - VOICE_AT) / 0.6) * (1 - E.smooth((t - (self.dur - 0.9)) / 0.6))
        E.put_text(f, self.CAP, 74, 24, a, True)


SHOTS = [
    ShotHouse(True, 7.9, "Papa tenia turno doble esa noche.\nMe tocaba cuidar a Tommy. Como siempre."),
    ShotWalk(),
    ShotHouse(False, 9.4, "Cuando llegue, la casa estaba a oscuras.\nY la ventana del cuarto de Tommy, abierta de par en par."),
]
STARTS = []
_s = 0.0
for _sh in SHOTS:
    STARTS.append(_s)
    _s += _sh.dur
TOTAL = _s


QUALITIES = {576: 1.0, 720: 1280 / 1024, 1080: 1920 / 1024}
CRF = {576: 26, 720: 25, 1080: 24}


def frames(scales):
    """Cada cuadro se dibuja una vez y se entrega en todas las resoluciones pedidas."""
    for shot in SHOTS:
        n = int(shot.dur * FPS)
        for i in range(n):
            t = i / FPS
            f = shot.frame(t).astype(np.float32)
            fade = E.smooth(t / 0.7) * (1 - E.smooth((t - (shot.dur - 0.6)) / 0.6))
            base = E.finish(f, t, fade=fade)
            out = {}
            for q, sc in scales.items():
                fl = E.upscale(base, sc).astype(np.float32)
                shot.caption(fl, t)      # el texto se dibuja ya a la resolucion final: queda nitido
                out[q] = np.clip(fl, 0, 255).astype(np.uint8)
            yield out


def still():
    plan = ((0, (2.5, 6.5)), (1, (3.0, 7.4, 8.4, 9.8)), (2, (3.0, 7.0, 8.6)))
    for idx, ts in plan:
        shot = SHOTS[idx]
        for t in ts:
            f = shot.frame(t).astype(np.float32)
            shot.caption(f, t)
            img = E.finish(f, t)
            cv2.imwrite(os.path.join(OUT, f"still_{idx}_{t:.1f}.png"), img[:, :, ::-1])


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "still"
    if mode == "still":
        still()
    else:
        wav = os.path.join(OUT, "apertura.wav")
        if not os.path.exists(wav):
            sys.exit("Primero corre: python audio.py")
        pedidas = {int(x): QUALITIES[int(x)] for x in sys.argv[2:]} if len(sys.argv) > 2 else dict(QUALITIES)
        vids = {q: E.Video(os.path.join(OUT, f"apertura_{q}.mp4"), audio=wav, crf=CRF[q], scale=sc) for q, sc in pedidas.items()}
        for fr in frames(pedidas):
            for q, img in fr.items():
                vids[q].write(img)
        for v in vids.values():
            v.close()
    print("listo", round(TOTAL, 1), "s", [round(s, 1) for s in STARTS])



