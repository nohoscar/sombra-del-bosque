"""Escenas de muerte en video (cortas, sin subtitulos): el Esbelto, La Llorona y Jeff.
Cada una la usa films/muerte_esbelto.py, muerte_llorona.py y muerte_jeff.py."""
import math
import numpy as np
import cv2
import engine as E
import figures as F
from engine import W, H
from scenelib import ForestShot, lerp

AA = cv2.LINE_AA


def _static(f, rect, amount, seed):
    x0, y0, x1, y1 = rect
    r = np.random.default_rng(seed)
    n = r.standard_normal((y1 - y0, x1 - x0, 1)).astype(np.float32) * amount
    f[y0:y1, x0:x1] += n


def _mix(base, over, a):
    return base * (1 - a) + over * a


# ---------------------------------------------------------------- caras de cerca
def esbelto_face(k, seed):
    f = np.zeros((H, W, 3), np.float32)
    f[:] = (6, 6, 9)
    cv2.ellipse(f, (512, 300), (150, 250), 0, 0, 360, (232, 232, 238), -1, AA)
    cv2.ellipse(f, (512, 300), (150, 250), 0, 0, 360, (150, 150, 160), 10, AA)
    f[:] = cv2.GaussianBlur(f, (0, 0), 3 + 3 * (1 - k))
    _static(f, (300, 60, 724, 560), 55 * k, seed)
    for y in range(60, 560, 9):                      # cortes de imagen
        if (y * 7 + seed) % 5 == 0:
            f[y:y + 3, :, :] = np.roll(f[y:y + 3, :, :], int(30 * math.sin(y + seed)), axis=1)
    return f


def llorona_face(k, seed, t):
    f = np.zeros((H, W, 3), np.float32)
    f[:] = (5, 7, 12)
    cv2.ellipse(f, (512, 300), (150, 215), 0, 0, 360, (200, 208, 220), -1, AA)           # cara palida
    cv2.ellipse(f, (512, 300), (150, 215), 0, 0, 360, (110, 120, 140), 8, AA)
    # pelo negro largo a los lados y sobre la frente
    cv2.ellipse(f, (512, 130), (178, 80), 0, 180, 360, (3, 3, 5), -1, AA)
    for i in range(34):
        side = -1 if i % 2 else 1
        x = 512 + side * (110 + (i // 2) * 9)
        sway = math.sin(t * 4 + i) * 5
        cv2.polylines(f, [np.array([(x, 120), (x + sway, 300), (x - sway, 560)], np.int32)], False, (3, 3, 5), 9, AA)
    for i in range(7):                                                                    # mechones sobre la frente
        x = 512 + (i - 3) * 22
        cv2.polylines(f, [np.array([(x, 110), (x + (i - 3) * 6, 190), (x + (i - 3) * 3, 235)], np.int32)], False, (3, 3, 5), 8, AA)
    cv2.ellipse(f, (456, 292), (24, 40), 0, 0, 360, (0, 0, 0), -1, AA)                  # ojos huecos
    cv2.ellipse(f, (568, 292), (24, 40), 0, 0, 360, (0, 0, 0), -1, AA)
    cv2.ellipse(f, (512, 410), (30, int(58 + 36 * k)), 0, 0, 360, (0, 0, 0), -1, AA)    # boca gritando
    for sx in (-1, 1):                                                                    # lagrimas negras
        cv2.polylines(f, [np.array([(512 + sx * 56, 330), (512 + sx * 60, 400), (512 + sx * 52, 470)], np.int32)], False, (6, 6, 10), 5, AA)
    f[:] = cv2.GaussianBlur(f, (0, 0), 1.8)
    _static(f, (240, 40, 784, 560), 28 * k, seed)
    return f

def jeff_face(k, seed):
    f = np.zeros((H, W, 3), np.float32)
    f[:] = (4, 4, 6)
    cv2.ellipse(f, (512, 310), (190, 240), 0, 0, 360, (238, 234, 226), -1, AA)
    cv2.ellipse(f, (512, 150), (205, 120), 0, 180, 360, (6, 6, 8), -1, AA)                   # pelo
    cv2.rectangle(f, (322, 130), (702, 215), (6, 6, 8), -1)
    for sx in (-1, 1):                                                                        # ojos sin parpados, con aros negros
        cv2.ellipse(f, (512 + sx * 82, 262), (56, 42), 0, 0, 360, (8, 8, 10), -1, AA)
        cv2.ellipse(f, (512 + sx * 82, 262), (40, 30), 0, 0, 360, (250, 250, 250), -1, AA)
        cv2.circle(f, (512 + sx * 82, 262), 7, (0, 0, 0), -1, AA)
    cv2.ellipse(f, (512, 395), (150, 92), 0, 0, 180, (120, 8, 8), -1, AA)                    # sonrisa tallada
    cv2.ellipse(f, (512, 395), (150, 92), 0, 0, 180, (170, 14, 14), 6, AA)
    cv2.line(f, (362, 393), (330, 345), (170, 14, 14), 7, AA)
    cv2.line(f, (662, 393), (694, 345), (170, 14, 14), 7, AA)
    for i in range(11):                                                                       # dientes
        x = 380 + i * 26
        h = 40 + 14 * math.sin(i)
        cv2.rectangle(f, (x, 396), (x + 16, int(396 + h)), (245, 245, 238), -1)
    f[:] = cv2.GaussianBlur(f, (0, 0), 1.6 + 2.5 * (1 - k))
    _static(f, (300, 40, 724, 560), 26 * k, seed)
    return f


# ---------------------------------------------------------------- figuras
def llorona_fig(f, x, ground, s, a, t):
    """Mujer de blanco, el pelo negro largo cubriendo la cara y el cuerpo, brazos hacia adelante."""
    lay = np.zeros_like(f)
    sw = math.sin(t * 3) * 4 * s
    h = 150 * s
    # vestido
    cv2.fillPoly(lay, [np.array([(x - 14 * s, ground - h * 0.86), (x + 14 * s, ground - h * 0.86), (x + 38 * s + sw, ground), (x + 12 * s, ground + 12 * s), (x - 6 * s, ground + 5 * s), (x - 38 * s + sw, ground)], np.int32)], (190, 198, 214), AA)
    cv2.ellipse(lay, (int(x), int(ground - h * 0.62)), (int(18 * s), int(30 * s)), 0, 0, 360, (210, 218, 232), -1, AA)
    # brazos largos que cuelgan y se extienden
    for sx in (-1, 1):
        cv2.polylines(lay, [np.array([(x + sx * 14 * s, ground - h * 0.82), (x + sx * 40 * s, ground - h * 0.58), (x + sx * 64 * s + sw, ground - h * 0.5)], np.int32)], False, (175, 184, 200), max(2, int(7 * s)), AA)
    # cabeza y pelo
    cv2.ellipse(lay, (int(x), int(ground - h * 0.96)), (int(18 * s), int(22 * s)), 0, 0, 360, (4, 4, 6), -1, AA)
    for i in range(9):
        dx = (i - 4) * 5.5 * s
        cv2.polylines(lay, [np.array([(x + dx, ground - h * 1.04), (x + dx * 1.3 + sw, ground - h * 0.7), (x + dx * 1.5 - sw, ground - h * 0.42)], np.int32)], False, (4, 4, 6), max(2, int(5 * s)), AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 1 + 3 * (1 - a))
    m = np.clip(lay.max(axis=2, keepdims=True) / 255.0, 0, 1) * a * 0.9
    f[:] = f * (1 - m) + lay * m
    E.glow(f, x, ground - h * 0.6, 110 * s, (140, 170, 230), 0.22 * a)

def jeff_fig(f, x, ground, s, a, t):
    lay = np.zeros_like(f)
    bob = math.sin(t * 18) * 3 * s
    cv2.rectangle(lay, (int(x - 8 * s), int(ground - 30 * s)), (int(x - 2 * s), int(ground)), (26, 28, 38), -1)
    cv2.rectangle(lay, (int(x + 2 * s), int(ground - 30 * s)), (int(x + 8 * s), int(ground)), (26, 28, 38), -1)
    cv2.rectangle(lay, (int(x - 14 * s), int(ground - 90 * s + bob)), (int(x + 14 * s), int(ground - 28 * s)), (225, 222, 214), -1)
    cv2.circle(lay, (int(x), int(ground - 104 * s + bob)), int(14 * s), (238, 234, 226), -1, AA)
    cv2.ellipse(lay, (int(x), int(ground - 110 * s + bob)), (int(15 * s), int(10 * s)), 0, 180, 360, (6, 6, 8), -1, AA)
    cv2.circle(lay, (int(x - 5 * s), int(ground - 104 * s + bob)), max(1, int(4 * s)), (0, 0, 0), -1, AA)
    cv2.circle(lay, (int(x + 5 * s), int(ground - 104 * s + bob)), max(1, int(4 * s)), (0, 0, 0), -1, AA)
    cv2.ellipse(lay, (int(x), int(ground - 98 * s + bob)), (int(11 * s), int(7 * s)), 0, 0, 180, (170, 14, 14), max(1, int(2 * s)), AA)
    m = np.clip(lay.max(axis=2, keepdims=True) / 255.0, 0, 1) * a
    f[:] = f * (1 - m) + lay * m


# ---------------------------------------------------------------- tomas
class _Base(ForestShot):
    dur = 6.0
    fade_in = 0.3
    fade_out = 0.15
    flies = 0
    seed = 77
    ground_y = 440
    AX = 300

    def alex(self, f, t, light=True, ang=0.03, power=0.6):
        hand = F.alex_back(f, self.AX, 490, 1.55, t, walk=False, face=1)
        if light:
            E.cone(f, hand[0], hand[1], ang, 440, 0.16, (205, 208, 170), power)
            E.glow(f, hand[0], hand[1], 26, (235, 235, 195), 0.6 * power)
        return hand

    def cam(self, t):
        sh = max(0.0, t - 2.0) * 0.004
        return 1.0 + 0.1 * E.smooth(t / self.dur) + sh * math.sin(t * 60), 0.5, 0.55


class MuerteEsbelto(_Base):
    dur = 6.0
    OFF = [(1.5, 1.66), (2.3, 2.5), (3.0, 3.26), (3.55, 3.8), (3.95, 4.18)]
    XS = [850, 740, 640, 540, 450, 392]
    SC = [0.8, 0.9, 1.0, 1.12, 1.28, 1.5]

    def lit(self, t):
        return not any(a <= t < b for a, b in self.OFF) and t < 4.18

    def stage(self, t):
        return sum(1 for a, b in self.OFF if t >= a)

    def actors(self, f, t):
        lit = self.lit(t)
        self.alex(f, t, light=lit)
        st = self.stage(t)
        if st > 0:
            E.slender(f, self.XS[st], 470, self.SC[st], 0.95 if not lit else 0.3)
        else:
            E.slender(f, self.XS[0], 470, self.SC[0], 0.2)

    def frame(self, t):
        f = super().frame(t)
        if t >= 5.0:
            return np.zeros_like(f)
        if t >= 4.35:
            a = min(1.0, (t - 4.35) / 0.1)
            f = _mix(f, esbelto_face(min(1.0, (t - 4.35) / 0.3), int(t * 90)), a)
        return f


class MuerteLlorona(_Base):
    dur = 6.0
    sky = ((6, 9, 22), (20, 28, 52))

    def actors(self, f, t):
        self.alex(f, t, light=False)
        if t > 0.8:
            k = E.smooth((t - 0.8) / 3.5)
            llorona_fig(f, lerp(900, 470, k), 480, lerp(0.55, 1.7, k), min(0.95, k * 1.4), t)

    def frame(self, t):
        f = super().frame(t)
        if t >= 5.0:
            return np.zeros_like(f)
        if t >= 4.3:
            a = min(1.0, (t - 4.3) / 0.12)
            f = _mix(f, llorona_face(min(1.0, (t - 4.3) / 0.25), int(t * 90), t), a)
        return f


class MuerteJeff(_Base):
    dur = 5.2
    sky = ((4, 5, 12), (12, 14, 26))
    OFF = [(2.0, 2.3), (2.9, 3.15)]

    def lit(self, t):
        return not any(a <= t < b for a, b in self.OFF) and t < 3.3

    def actors(self, f, t):
        lit = self.lit(t)
        ang = lerp(-0.12, 0.05, E.smooth(t / 1.2)) if t < 1.2 else 0.05
        self.alex(f, t, light=lit, ang=ang, power=0.7)
        xs = lerp(820, 380, E.smooth((t - 0.8) / 2.4))
        sc = lerp(0.6, 1.5, E.smooth((t - 0.8) / 2.4))
        if t > 0.8:
            jeff_fig(f, xs, 490, sc, 0.95 if lit else 0.5, t)

    def frame(self, t):
        f = super().frame(t)
        if t >= 4.3:
            return np.zeros_like(f)
        if t >= 3.3:
            a = min(1.0, (t - 3.3) / 0.1)
            f = _mix(f, jeff_face(min(1.0, (t - 3.3) / 0.3), int(t * 90)), a)
        return f


# ---------------------------------------------------------------- audio
def audio_esbelto(mix):
    mix.ambience(0.12)
    mix.wind(0.1)
    mix.heart(0.2, 4.4, 0.1, 0.4, 90, 170)
    mix.static(1.4, 4.4, 0.1)
    mix.riser(0.8, 4.35, 0.3, 200, 2400)
    for tt in (1.5, 2.3, 3.0, 3.55, 3.95):
        mix.hit(tt, 0.35, 55)
    mix.hit(4.35, 1.0, 40)
    mix.static(4.35, 4.95, 0.45)
    mix.silence(5.0, 6.0, 0.0)


def audio_llorona(mix):
    mix.ambience(0.12)
    mix.wind(0.12)
    mix.heart(0.5, 4.3, 0.06, 0.3, 70, 150)
    mix.voice("ll_1", 0.9, 0.6, pan=0.6)
    mix.voice("ll_2", 2.5, 0.8, pan=0.3)
    mix.riser(2.0, 4.25, 0.25, 250, 1800)
    mix.hit(4.3, 0.9, 42)
    mix.voice("ll_3", 4.28, 1.0)
    mix.static(4.3, 4.95, 0.35)
    mix.silence(5.0, 6.0, 0.0)


def audio_jeff(mix):
    mix.ambience(0.1)
    mix.wind(0.08)
    mix.voice("j_1", 0.3, 0.7, pan=0.5)
    mix.voice("j_2", 1.3, 0.9, pan=0.2)
    mix.heart(0.3, 3.3, 0.1, 0.4, 90, 170)
    mix.riser(1.5, 3.3, 0.28, 200, 2200)
    for tt in (2.0, 2.9):
        mix.hit(tt, 0.4, 52)
    mix.hit(3.3, 1.0, 40)
    mix.voice("j_3", 3.3, 1.0)
    mix.static(3.3, 4.3, 0.3)
    mix.silence(4.3, 5.2, 0.0)




# ---------------------------------------------------------------- cordura
def alex_face(k, seed, t):
    """Su propia cara, gritando, con un doble que se desfasa."""
    f = np.zeros((H, W, 3), np.float32)
    f[:] = (5, 6, 10)
    for off, a in ((26, 0.35), (-18, 0.3), (0, 1.0)):
        lay = np.zeros_like(f)
        cx = 512 + off
        cv2.ellipse(lay, (cx, 320), (150, 205), 0, 0, 360, (196, 168, 146), -1, AA)           # cara
        cv2.ellipse(lay, (cx, 150), (165, 95), 0, 180, 360, (40, 30, 24), -1, AA)             # pelo
        cv2.polylines(lay, [np.array([(cx - 150, 560), (cx - 120, 500), (cx + 120, 500), (cx + 150, 560)], np.int32)], False, (40, 80, 56), 40, AA)   # sudadera verde
        for sx in (-1, 1):                                                                    # ojos muy abiertos, pupilas diminutas
            cv2.ellipse(lay, (cx + sx * 62, 292), (38, 30), 0, 0, 360, (240, 240, 236), -1, AA)
            cv2.circle(lay, (cx + sx * 62 + int(math.sin(t * 9 + sx) * 5), 292), 6, (10, 10, 10), -1, AA)
            cv2.polylines(lay, [np.array([(cx + sx * 100, 250), (cx + sx * 56, 238)], np.int32)], False, (40, 30, 24), 7, AA)
        cv2.ellipse(lay, (cx, 430), (46, int(52 + 40 * k)), 0, 0, 360, (12, 4, 6), -1, AA)    # boca gritando
        m = np.clip(lay.max(axis=2, keepdims=True) / 255.0, 0, 1) * a
        f[:] = f * (1 - m) + lay * m
    f[:] = cv2.GaussianBlur(f, (0, 0), 1.6 + 2.0 * (1 - k))
    _static(f, (220, 40, 804, 560), 30 * k, seed)
    for y in range(40, 560, 11):
        if (y * 5 + seed) % 4 == 0:
            f[y:y + 3, :, :] = np.roll(f[y:y + 3, :, :], int(26 * math.sin(y + seed)), axis=1)
    return f


def child_fig(f, x, ground, s, a, t):
    """Silueta de nino (como Tommy) con borde azul frio. Aparece de la nada."""
    lay = np.zeros_like(f)
    sway = math.sin(t * 2 + x) * 2 * s
    cv2.rectangle(lay, (int(x - 9 * s), int(ground - 36 * s)), (int(x + 9 * s), int(ground)), (60, 72, 100), -1)
    cv2.rectangle(lay, (int(x - 13 * s), int(ground - 78 * s)), (int(x + 13 * s), int(ground - 34 * s)), (70, 86, 120), -1)
    cv2.circle(lay, (int(x + sway), int(ground - 92 * s)), int(13 * s), (84, 100, 136), -1, AA)
    for sx in (-1, 1):
        cv2.line(lay, (int(x + sx * 13 * s), int(ground - 74 * s)), (int(x + sx * 18 * s), int(ground - 40 * s)), (70, 86, 120), max(2, int(6 * s)))
    lay = cv2.GaussianBlur(lay, (0, 0), 1.2)
    m = np.clip(lay.max(axis=2, keepdims=True) / 255.0, 0, 1) * a
    f[:] = f * (1 - m) + lay * m
    E.glow(f, x, ground - 55 * s, 60 * s, (130, 170, 240), 0.3 * a)


class MuerteCordura(_Base):
    dur = 6.0
    sky = ((6, 8, 20), (16, 18, 38))
    APPEAR = [(0.9, 820, 0.8), (1.3, 700, 0.9), (1.7, 120, 0.8), (2.1, 610, 1.0), (2.5, 200, 0.95), (2.9, 520, 1.1), (3.2, 900, 1.1), (3.5, 430, 1.3)]

    def lit(self, t):
        # La luz parpadea cada vez mas y se apaga
        if t >= 3.9:
            return False
        if t > 2.0:
            return math.sin(t * 31) > -0.35 + 0.5 * E.smooth((t - 2.0) / 1.9)
        return True

    def actors(self, f, t):
        self.alex(f, t, light=self.lit(t), power=0.6)
        for t0, x, s in self.APPEAR:
            if t >= t0:
                a = min(0.95, (t - t0) * 6)
                # parpadean: a veces no estan
                if t > 2.2 and math.sin(t * 17 + x) < -0.7:
                    continue
                child_fig(f, x + 14 * math.sin(t * 1.3 + s), 480, s, a, t)

    def frame(self, t):
        f = super().frame(t)
        if t >= 5.0:
            return np.zeros_like(f)
        if 0 < t < 4.3 and t > 2.4:                     # la imagen se rompe
            r = np.random.default_rng(int(t * 40))
            for _ in range(int(3 + 8 * (t - 2.4) / 1.9)):
                y = int(r.integers(60, 500))
                f[y:y + 3, :, :] = np.roll(f[y:y + 3, :, :], int(r.integers(-30, 30)), axis=1)
        if t >= 4.3:
            a = min(1.0, (t - 4.3) / 0.1)
            f = _mix(f, alex_face(min(1.0, (t - 4.3) / 0.3), int(t * 90), t), a)
        return f


def audio_cordura(mix):
    mix.ambience(0.1)
    mix.wind(0.08)
    mix.heart(0.2, 4.3, 0.08, 0.45, 80, 175)
    for i, tt in enumerate((0.7, 1.3, 1.9, 2.5, 3.0, 3.5)):
        mix.whisper(1 + i % 3, tt, 0.28 + 0.06 * i, pan=(-0.8 if i % 2 else 0.8))
    mix.voice("n2_tommy", 1.8, 0.7, pan=-0.4)
    mix.riser(1.2, 4.25, 0.3, 180, 2600)
    mix.static(2.4, 4.3, 0.12)
    mix.hit(4.3, 1.0, 40)
    mix.static(4.3, 4.95, 0.45)
    mix.silence(5.0, 6.0, 0.0)
