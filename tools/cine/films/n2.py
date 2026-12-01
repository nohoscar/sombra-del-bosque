"""Antes de la Noche 2: Alex llega al arco del Campamento Willow; la fogata arde sola (voz c2_1)."""
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import engine as E
import figures as F
import mixlib
from scenelib import ForestShot, lerp, band
from engine import W, H

T0 = 0.8
VOICE = "c2_1"
VD = mixlib.voice_dur(VOICE)
KIDS_T = 11.75            # siluetas de ninos: 3 cuadros, cuando la voz dice "la fogata"
FIRE = (572, 452)
SIGN_C = (572, 306)
SIGN_ANG = 6.0            # grados, en sentido horario (el extremo derecho cae)


def _font(size):
    for p in ("C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/georgia.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def make_sign():
    """Letrero de madera con CAMPAMENTO WILLOW (PIL), torcido y con una esquina rota. Devuelve (rgb, alpha)."""
    w, h, m = 296, 58, 24
    img = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((m, m, m + w, m + h), radius=7, fill=(74, 54, 38, 255), outline=(24, 16, 10, 255), width=3)
    r = E.rng(5)
    for k in range(6):
        y = m + 9 + k * 10
        d.line((m + 3, y, m + w - 3, y + int(r.integers(-1, 2))), fill=(56, 40, 28, 255), width=1)
    d.text((m + w / 2, m + h / 2 + 1), "CAMPAMENTO WILLOW", font=_font(25), fill=(224, 212, 164, 255), anchor="mm")
    for _ in range(14):   # raspones de pintura gastada
        x0 = m + int(r.integers(10, w - 10))
        y0 = m + int(r.integers(8, h - 8))
        d.line((x0, y0, x0 + int(r.integers(3, 10)), y0 + int(r.integers(-3, 3))), fill=(74, 54, 38, 255), width=2)
    d.polygon([(m + w, m), (m + w - 30, m), (m + w, m + 26)], fill=(0, 0, 0, 0))     # esquina rota
    d.polygon([(m, m + h), (m + 20, m + h), (m, m + h - 14)], fill=(0, 0, 0, 0))
    img = img.rotate(-SIGN_ANG, expand=True, resample=Image.BICUBIC)
    a = np.asarray(img, np.float32)
    return a[..., :3], a[..., 3] / 255.0


def blit(f, rgb, al, cx, cy, mul=1.0):
    h, w = al.shape
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    fx0, fy0, fx1, fy1 = max(0, x0), max(0, y0), min(f.shape[1], x0 + w), min(f.shape[0], y0 + h)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    a = al[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0][..., None]
    c = rgb[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0] * mul
    f[fy0:fy1, fx0:fx1] = f[fy0:fy1, fx0:fx1] * (1 - a) + c * a


def tent(f, x, base, w, h, col):
    pts = np.array([(x - w, base), (x, base - h), (x + w, base)], np.int32)
    cv2.fillPoly(f, [pts], col, lineType=cv2.LINE_AA)
    cv2.fillPoly(f, [np.array([(x - w * 0.22, base), (x + 1, base - h * 0.62), (x + w * 0.22, base)], np.int32)],
                 (3, 4, 7), lineType=cv2.LINE_AA)
    cv2.line(f, (x, int(base - h)), (x, int(base - h - 6)), (30, 24, 20), 2, cv2.LINE_AA)


def cabin(f, x0, x1, base, wall, roof_h, col, roof_col):
    cv2.rectangle(f, (x0, base - wall), (x1, base), col, -1, cv2.LINE_AA)
    pts = np.array([(x0 - 8, base - wall), ((x0 + x1) // 2, base - wall - roof_h), (x1 + 8, base - wall)], np.int32)
    cv2.fillPoly(f, [pts], roof_col, lineType=cv2.LINE_AA)
    wx = x0 + (x1 - x0) // 4
    cv2.rectangle(f, (wx, base - wall + 12), (wx + 12, base - wall + 26), (4, 5, 9), -1, cv2.LINE_AA)
    cv2.rectangle(f, (x1 - (x1 - x0) // 3, base - 28), (x1 - (x1 - x0) // 3 + 14, base), (4, 5, 9), -1, cv2.LINE_AA)


class Campamento(ForestShot):
    dur = 15.0
    seed = 80
    ground = ((24, 28, 36), (8, 10, 14))
    flies = 5
    fog_col = (74, 84, 108)

    def setup(self):
        self.sign_rgb, self.sign_a = make_sign()
        self.cfog = E.noise(W, H, 91)

    def alex_x(self, t):
        return -70 + 370 * E.smooth((t - 0.3) / 6.6) if False else float(np.interp(t, [0, 0.3, 6.9], [-70, -70, 300]))

    def walking(self, t):
        return 0.3 < t < 6.9

    def flick(self, t):
        v = 0.78 + 0.16 * math.sin(t * 13.0) + 0.10 * math.sin(t * 29.0 + 1.3) + 0.07 * math.sin(t * 5.1)
        return max(0.35, min(1.25, v)) * (0.55 + 0.45 * E.smooth(t / 3.0))

    # --------------------------------------------------------------- campamento
    def mid(self, f, t):
        # cabanas y tiendas oscuras, entre la niebla
        cabin(f, 130, 250, 446, 56, 34, (26, 32, 44), (18, 22, 32))
        cabin(f, 790, 920, 448, 62, 36, (26, 32, 44), (18, 22, 32))
        tent(f, 330, 458, 50, 52, (34, 46, 62))
        tent(f, 468, 462, 42, 46, (36, 48, 64))
        tent(f, 676, 462, 44, 48, (36, 48, 64))
        tent(f, 772, 466, 38, 42, (32, 44, 60))
        tent(f, 975, 468, 44, 48, (30, 42, 58))
        # niebla del campamento por delante de lo lejano
        E.paint(f, np.roll(self.cfog, int(t * 12), axis=1) * band(462, 34), self.fog_col, 0.4)
        self.arch(f)
        self.fire(f, t)

    def arch(self, f):
        wood, hi, lo = (48, 36, 28), (78, 62, 46), (28, 20, 15)
        # pilares podridos, un poco chuecos
        for (xb, xt) in ((404, 408), (742, 738)):
            cv2.line(f, (xb, 482), (xt, 250), lo, 30, cv2.LINE_AA)
            cv2.line(f, (xb, 482), (xt, 250), wood, 24, cv2.LINE_AA)
            cv2.line(f, (xb - 6, 482), (xt - 6, 250), hi, 3, cv2.LINE_AA)
            for k in range(5):      # grietas y musgo
                y = 290 + k * 38
                cv2.line(f, (xt - 4 + k % 2 * 6, y), (xt - 2 + k % 2 * 6, y + 20), lo, 2, cv2.LINE_AA)
                cv2.circle(f, (xt + 8 - k % 3 * 5, y + 8), 4, (30, 52, 36), -1, cv2.LINE_AA)
        # viga curva
        pts = []
        for i in range(0, 41):
            u = i / 40.0
            x = lerp(402, 742, u)
            y = lerp(268, 262, u) - math.sin(u * math.pi) * 34
            pts.append((int(x), int(y)))
        pts = np.array(pts, np.int32)
        cv2.polylines(f, [pts], False, lo, 26, cv2.LINE_AA)
        cv2.polylines(f, [pts], False, wood, 20, cv2.LINE_AA)
        cv2.polylines(f, [pts - [0, 6]], False, hi, 2, cv2.LINE_AA)
        for (x, y) in ((402, 268), (742, 262)):         # puntas rotas
            cv2.circle(f, (x, y), 15, wood, -1, cv2.LINE_AA)
        # cuerdas y letrero torcido
        th = math.radians(SIGN_ANG)
        for dx in (-120, 120):
            cx = SIGN_C[0] + dx * math.cos(th) + 32 * math.sin(th)
            cy = SIGN_C[1] + dx * math.sin(th) - 32 * math.cos(th)
            bx = cx
            by = lerp(268, 262, (bx - 402) / 340.0) - math.sin((bx - 402) / 340.0 * math.pi) * 34
            cv2.line(f, (int(bx), int(by)), (int(cx), int(cy)), (20, 15, 11), 3, cv2.LINE_AA)
        blit(f, self.sign_rgb, self.sign_a, SIGN_C[0], SIGN_C[1])

    def fire(self, f, t):
        x, y = FIRE
        fl = self.flick(t)
        # troncos
        cv2.line(f, (x - 14, y + 2), (x + 12, y - 2), (30, 20, 14), 5, cv2.LINE_AA)
        cv2.line(f, (x + 14, y + 2), (x - 10, y - 2), (24, 16, 11), 5, cv2.LINE_AA)
        for k, (dx, hh, w) in enumerate(((-7, 20, 6), (0, 30, 8), (8, 18, 6))):
            hh = hh * (0.7 + 0.5 * fl) * (0.85 + 0.15 * math.sin(t * 17 + k * 2))
            sway = math.sin(t * 9 + k * 1.7) * 3
            pts = np.array([(x + dx - w, y), (x + dx - w * 0.6, y - hh * 0.5), (x + dx + sway, y - hh),
                            (x + dx + w * 0.6, y - hh * 0.5), (x + dx + w, y)], np.int32)
            cv2.fillPoly(f, [pts], (255, 150, 50), lineType=cv2.LINE_AA)
            cv2.fillPoly(f, [np.array([(x + dx - w * 0.5, y), (x + dx + sway * 0.6, y - hh * 0.62), (x + dx + w * 0.5, y)], np.int32)],
                         (255, 224, 150), lineType=cv2.LINE_AA)
        # luz naranja que ilumina suelo, tiendas y arco
        E.glow(f, x, y - 10, 300, (255, 120, 40), 0.55 * fl)
        E.glow(f, x, y - 8, 90, (255, 170, 80), 0.7 * fl)
        # siluetas de ninos sentados: 3 cuadros, casi subliminal
        if KIDS_T <= t < KIDS_T + 3 / 24 - 1e-6:
            for (kx, ky, s) in ((520, 463, 1.0), (538, 472, 1.15), (606, 472, 1.15), (626, 462, 1.0), (590, 481, 1.25)):
                m = np.zeros(f.shape[:2], np.float32)
                cv2.ellipse(m, (kx, int(ky - 11 * s)), (int(8 * s), int(11 * s)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
                cv2.circle(m, (kx, int(ky - 26 * s)), int(5.5 * s), 1.0, -1, cv2.LINE_AA)
                cv2.ellipse(m, (kx, ky), (int(11 * s), int(3.5 * s)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
                a = (m * 0.92)[..., None]
                f[:] = f * (1 - a) + np.array((5, 4, 7), np.float32) * a

    # --------------------------------------------------------------- Alex
    def actors(self, f, t):
        x = self.alex_x(t)
        walk = self.walking(t)
        hand = F.alex_back(f, x, 490, 1.55, t, walk=walk)
        up = E.smooth((t - 7.0) / 1.0)
        ang = -0.10 * up + 0.03 * math.sin(t * 11) * (1 if walk else 0.3)
        E.cone(f, hand[0] + 4, hand[1], ang, 430, 0.16, (190, 196, 170), 0.55)
        E.glow(f, hand[0] + 6, hand[1], 26, (230, 230, 190), 0.6)
        # la fogata tine de naranja el costado de Alex que da hacia ella
        E.glow(f, x + 14, 440, 70, (255, 130, 50), 0.12 * self.flick(t) * E.smooth((x - 100) / 200))

    def cam(self, t):
        k = E.smooth(t / self.dur)
        return lerp(1.0, 1.13, k), lerp(0.42, 0.55, k), 0.57


SHOTS = [Campamento()]
SUBS = [(T0, T0 + VD,
         "El sendero termina en un campamento de verano. Un arco podrido:\n"
         "Campamento Willow. Cerrado hace décadas. Pero alguien dejó encendida la fogata.")]
STILLS = [(0, 3.0), (0, 8.0), (0, KIDS_T + 0.02), (0, 14.0)]


def audio(mix, starts):
    mix.ambience(0.18)
    mix.wind(0.14)
    mix.crickets(0, 7.0, 0.06)
    mix.fire(3.5, 15, 0.05, 0.3)
    mix.fire(9.5, 15, 0.12, 0.3)
    mix.pad([(0, 0), (3, 0.05), (10, 0.1), (13, 0.14), (15, 0)])
    walk = [0.55 + k * 0.45 for k in range(15) if 0.55 + k * 0.45 < 6.9]
    mix.steps(walk, 0.1, 0.32, -0.9, -0.1)
    mix.voice(VOICE, T0)
    mix.hit(KIDS_T, 0.4, 42)
    mix.gust(8.5, 2.5, 0.2)
