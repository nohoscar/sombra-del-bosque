"""Antes de la Noche 4 (El Claro): circulos de piedras con nombres de ninos; la ultima dice TOMMY (voz c4_1)."""
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import engine as E
import figures as F
import mixlib
from scenelib import ForestShot, lerp, band
from engine import W, H

T0 = 1.2
VOICE = "c4_1"
VD = mixlib.voice_dur(VOICE)
TT = T0 + 12.0          # en la voz, "Tommy" suena hacia el segundo 12.0
DUR = 19.0

CX, CY = 560, 412       # centro de los circulos (suelo)
GROUND = 366
STONE = (58, 66, 82)
STONE_HI = (104, 118, 140)
STONE_LO = (24, 28, 38)
TOMMY_X, TOMMY_G = 742, 494


def text_mask(txt, w, h, size=160):
    font = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", size)
    img = Image.new("L", (size * len(txt), int(size * 1.5)), 0)
    d = ImageDraw.Draw(img)
    d.text((6, 4), txt, fill=255, font=font)
    bb = img.getbbox()
    img = img.crop(bb).resize((w, h), Image.LANCZOS)
    return np.asarray(img, np.float32) / 255.0


TOMMY_MASK = text_mask("TOMMY", 62, 15)


def stone(f, x, g, w, h, seed, glow=0.0, col=(150, 190, 210), name=0.0):
    """Piedra erguida, redondeada, con grietas. (x, g) es el pie. glow 0..1 = nombre que brilla."""
    r = np.random.default_rng(seed)
    # sombra de contacto
    sh = np.zeros(f.shape[:2], np.float32)
    cv2.ellipse(sh, (int(x + w * 0.1), int(g)), (int(w * 0.75), max(2, int(w * 0.14))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    sh = cv2.GaussianBlur(sh, (0, 0), max(1.5, w * 0.1))
    f *= (1 - sh * 0.6)[..., None]
    lean = r.uniform(-0.07, 0.07) * w
    m = np.zeros(f.shape[:2], np.uint8)
    pts = [(x - w / 2, g), (x - w / 2 + lean * 0.3, g - h * 0.55), (x + lean, g - h), (x + w / 2 + lean * 0.3, g - h * 0.55), (x + w / 2, g)]
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255, cv2.LINE_AA)
    cv2.ellipse(m, (int(x + lean), int(g - h + w * 0.28)), (int(w * 0.46), int(w * 0.32)), 0, 180, 360, 255, -1, cv2.LINE_AA)
    cv2.ellipse(m, (int(x + lean * 0.4), int(g - h * 0.5)), (int(w * 0.5), int(h * 0.5)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    cv2.rectangle(m, (int(x - w * 0.5), int(g - h * 0.3)), (int(x + w * 0.5), int(g)), 255, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 0.8)
    x0, x1 = max(0, int(x - w - 8)), min(W, int(x + w + 8))
    y0, y1 = max(0, int(g - h - 8)), min(f.shape[0], int(g + 6))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    mk = (m[y0:y1, x0:x1].astype(np.float32) / 255.0)[..., None]
    u = np.clip((xx - (x - w / 2)) / w, 0, 1)
    vv = np.clip((g - yy) / h, 0, 1)
    k = (1 - u) ** 1.2 * 0.8 + 0.2                      # luz de luna desde la izquierda
    k = (k * (0.55 + 0.45 * vv))[..., None]
    base = np.array(STONE_LO, np.float32) + (np.array(STONE_HI, np.float32) - np.array(STONE_LO, np.float32)) * k
    base = base * (0.96 + 0.04 * np.sin(xx * 0.9 + yy * 0.7 + seed))[..., None]
    f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - mk) + base * mk
    # grietas
    for _ in range(2):
        cx0 = x + r.uniform(-0.25, 0.25) * w
        cy0 = g - h * r.uniform(0.3, 0.9)
        pts = [(cx0, cy0)]
        for _j in range(3):
            pts.append((pts[-1][0] + r.uniform(-0.12, 0.12) * w, pts[-1][1] + r.uniform(0.05, 0.14) * h))
        cv2.polylines(f, [np.array(pts, np.int32)], False, STONE_LO, 1, cv2.LINE_AA)
    # nombre: rayas tenues que brillan
    if glow > 0.01:
        lines = int(r.integers(2, 4))
        for j in range(lines):
            yl = g - h * (0.7 - j * 0.14)
            ln = w * r.uniform(0.3, 0.55)
            xl = x + lean * 0.5 - ln / 2
            segs = int(r.integers(3, 6))
            for sgi in range(segs):
                xa = xl + ln * sgi / segs
                xb = xa + ln / segs * 0.6
                cv2.line(f, (int(xa), int(yl + r.uniform(-1, 1))), (int(xb), int(yl + r.uniform(-1, 1))), tuple(int(c * glow) for c in col), max(1, int(w / 40)), cv2.LINE_AA)
        E.glow(f, x + lean * 0.5, g - h * 0.55, int(w * 0.8), col, 0.22 * glow)


def kid(f, x, g, s, alpha):
    """Silueta pequena de nino de pie, palida y borrosa."""
    lay = np.zeros(f.shape[:2], np.float32)
    cv2.circle(lay, (int(x), int(g - 40 * s)), int(6 * s), 1.0, -1, cv2.LINE_AA)
    cv2.ellipse(lay, (int(x), int(g - 24 * s)), (int(8 * s), int(14 * s)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    cv2.line(lay, (int(x - 3 * s), int(g - 14 * s)), (int(x - 3 * s), int(g)), 1.0, max(1, int(4 * s)), cv2.LINE_AA)
    cv2.line(lay, (int(x + 3 * s), int(g - 14 * s)), (int(x + 3 * s), int(g)), 1.0, max(1, int(4 * s)), cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.6)
    a = (lay * alpha)[..., None]
    f[:] = f * (1 - a) + np.array((150, 175, 215), np.float32) * a


class Claro(ForestShot):
    dur = DUR
    seed = 140
    ground = ((24, 30, 42), (8, 10, 16))
    ground_y = GROUND
    flies = 0
    moon = None
    fog_col = (78, 92, 124)
    far_col = (12, 17, 32)
    mid_col = (8, 11, 22)
    layer_h = ((120, 210), (170, 280), (330, 470))

    def setup(self):
        # luna grande y fria pintada en el cielo (los arboles quedan por delante)
        sk = self.skyimg
        mx, my = 400, 212
        E.glow(sk, mx, my, 330, (70, 90, 130), 0.5)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
        disc = np.clip((78 - d) / 2.0, 0, 1)[..., None]
        shade = (0.96 + 0.04 * np.sin(xx * 0.09) * np.cos(yy * 0.11))[..., None]
        sk[:] = sk * (1 - disc) + np.array((222, 232, 242), np.float32) * disc * shade
        self.stars = [s for s in self.stars if math.hypot(s[0] - mx, s[1] - my) > 120]
        # piedras de los circulos (perspectiva eliptica)
        r = E.rng(7)
        rings = [(190, 9), (310, 14), (450, 19), (620, 24)]
        self.stones = []
        n = 0
        for ri, (a, cnt) in enumerate(rings):
            for j in range(cnt):
                ang = j / cnt * 2 * math.pi + r.uniform(-0.08, 0.08) + ri * 0.4
                x = CX + math.cos(ang) * a
                g = CY + math.sin(ang) * a * 0.17
                if math.hypot(x - TOMMY_X, (g - TOMMY_G) * 3) < 95 or g > 515 or x < -40 or x > W + 40:
                    continue
                s = 0.55 + 0.75 * (g - GROUND) / (515 - GROUND)
                w = (34 + r.uniform(-4, 6)) * s
                h = (74 + r.uniform(-12, 22)) * s
                named = r.random() < 0.55
                self.stones.append(dict(x=x, g=g, w=w, h=h, seed=n, named=named, ph=r.uniform(0, 6.28), ring=ri))
                n += 1
        self.stones.sort(key=lambda d: d["g"])
        self.fogx = E.noise(W, H, 190)

    def alex_x(self, t):
        return float(np.interp(t, [0, 0.8, 14.0, 15.2, DUR], [-60, -20, 585, 600, 600]))

    def walking(self, t):
        return t < 14.6

    def stone_draw(self, f, d, t):
        k = E.smooth((t - 1.5) / 7.0)
        gl = (0.35 + 0.3 * math.sin(t * 1.4 + d["ph"])) * (0.5 + 0.5 * k) if d["named"] else 0.0
        stone(f, d["x"], d["g"], d["w"], d["h"], d["seed"], gl)

    def tommy_stone(self, f, t):
        x, g, w, h = TOMMY_X, TOMMY_G, 88, 128
        stone(f, x, g, w, h, 99, 0.0)
        # el nombre tallado, con brillo calido y fresco
        k = E.smooth((t - 9.0) / 3.0)
        pulse = 0.85 + 0.15 * math.sin(t * 5.0)
        tx0, ty0 = int(x - 31), int(g - h * 0.62)
        th, tw = TOMMY_MASK.shape
        m = TOMMY_MASK
        roi = f[ty0 - 30:ty0 + th + 30, tx0 - 30:tx0 + tw + 30]
        mm = np.zeros(roi.shape[:2], np.float32)
        mm[30:30 + th, 30:30 + tw] = m
        halo = cv2.GaussianBlur(mm, (0, 0), 7)[..., None]
        core = cv2.GaussianBlur(mm, (0, 0), 0.7)[..., None]
        roi *= (1 - core * 0.55 * k)
        roi += halo * np.array((255, 150, 60), np.float32) * 1.2 * k * pulse
        roi += core * np.array((255, 225, 150), np.float32) * 1.0 * k * pulse
        E.glow(f, x, g - h * 0.55, 90, (255, 150, 70), 0.28 * k * pulse)
        # fecha tallada, mas tenue
        cv2.line(f, (int(x - 14), int(ty0 + th + 9)), (int(x + 14), int(ty0 + th + 9)), (int(150 * k), int(120 * k), int(80 * k)), 1, cv2.LINE_AA)
        # trozo de gorra roja colgado de la piedra
        sw = math.sin(t * 1.7) * 1.5
        cx, cy = x + 36, g - h * 0.82
        cv2.line(f, (int(cx - 6), int(cy - 6)), (int(cx + 2 + sw), int(cy + 8)), (70, 20, 20), 1, cv2.LINE_AA)
        pts = np.array([(cx - 10, cy + 2), (cx + 12 + sw, cy + 6), (cx + 15 + sw, cy + 18), (cx + 2 + sw, cy + 24), (cx - 8, cy + 14)], np.int32)
        cv2.fillPoly(f, [pts], (176, 44, 38), cv2.LINE_AA)
        cv2.polylines(f, [pts], True, (110, 26, 24), 1, cv2.LINE_AA)
        cv2.line(f, (int(cx - 4), int(cy + 8)), (int(cx + 9 + sw), int(cy + 12)), (214, 90, 72), 1, cv2.LINE_AA)

    def actors(self, f, t):
        ax = self.alex_x(t)
        ag = 500
        walk = self.walking(t)
        drawn = False
        items = list(self.stones)
        for d in items:
            if not drawn and d["g"] > ag:
                self.alex(f, ax, ag, t, walk)
                drawn = True
            if d["g"] > ag:
                pass
            self.stone_draw(f, d, t)
        if not drawn:
            self.alex(f, ax, ag, t, walk)
        self.tommy_stone_pre = True

    def alex(self, f, ax, ag, t, walk):
        # la piedra de Tommy queda detras de Alex
        self.tommy_stone(f, t)
        hand = F.alex_back(f, ax, ag, 1.5, t, walk=walk)
        up = E.smooth((t - 12.0) / 1.5)
        ang = 0.1 - 0.26 * up + 0.03 * math.sin(t * 9) * (1 if walk else 0.3)
        E.cone(f, hand[0] + 4, hand[1], ang, 330, 0.16, (190, 205, 200), 0.55)
        E.glow(f, hand[0] + 5, hand[1], 24, (220, 230, 210), 0.7)

    def front(self, f, t):
        # niebla baja que se arrastra entre las piedras
        for j, (yy, sp, al) in enumerate(((440, 18, 0.34), (500, -28, 0.4), (540, 38, 0.32))):
            fog = np.roll(self.fogx, int(t * sp * (1 if j != 1 else -1)) + j * 300, axis=1)
            fog = np.clip((fog - 0.3) * 1.8, 0, 1)
            E.paint(f, fog * band(yy, 34), self.fog_col, al)
        # siluetas de ninos dentro del circulo exterior, por unos cuadros
        flick = 0.0
        for a, b in ((TT, TT + 3 / 24.0), (TT + 0.22, TT + 0.22 + 2 / 24.0)):
            if a <= t < b:
                flick = 0.9
        if t >= TT + 0.5:
            flick = max(flick, 0.5 * (1 - E.smooth((t - TT - 0.5) / 0.9)))
        if flick > 0.01:
            spots = [(250, 436, 0.9), (330, 452, 1.05), (430, 438, 0.85), (520, 462, 1.1), (640, 440, 0.9),
                     (860, 448, 1.0), (930, 470, 1.2), (150, 470, 1.2)]
            for sx, sg, ss in spots:
                kid(f, sx, sg, ss * 1.1, flick)
        # polvillo frio
        r = E.rng(5)
        for i in range(26):
            px = (r.uniform(0, W) + t * r.uniform(6, 20)) % W
            py = r.uniform(250, 520) + math.sin(t * 0.8 + i) * 6
            cv2.circle(f, (int(px), int(py)), 1, (150, 170, 200), -1, cv2.LINE_AA)
        # golpe suave en "Tommy": un destello frio apenas
        if TT - 0.1 < t < TT + 0.6:
            f *= 1 - 0.18 * math.sin((t - TT + 0.1) / 0.7 * math.pi)

    def cam(self, t):
        k = E.smooth(t / 17.0)
        zoom = lerp(1.0, 2.1, k ** 1.15)
        cx = lerp(0.46, 0.70, k)
        cy = lerp(0.55, 0.72, k)
        sh = 0.0015 * math.sin(t * 2.3)
        return zoom, cx + sh, cy


SHOTS = [Claro()]
SUBS = [(T0, T0 + 7.2, "Un claro, con círculos de piedra.\nEn cada piedra, un nombre de niño y un año."),
        (T0 + 8.8, T0 + VD, "Y en la última... el nombre de Tommy.\nRecién tallado.")]
STILLS = [(0, 1.5), (0, 6.0), (0, 11.0), (0, 13.25), (0, 13.9), (0, 17.5)]


def audio(mix, starts):
    mix.ambience(0.05)
    mix.wind(0.22, 60, 700)
    mix.pad([(0, 0), (2, 0.06), (8, 0.12), (13, 0.1), (17, 0.16), (19, 0)], freqs=(55.0, 82.41, 110.0, 130.81, 164.81),
            gains=(1.0, 0.6, 0.7, 0.5, 0.35))
    mix.gust(2.0, 3.0, 0.2)
    mix.gust(9.5, 3.0, 0.2)
    mix.steps([0.6 + k * 0.5 for k in range(28) if 0.6 + k * 0.5 < 14.0], 0.05, 0.2, -0.8, 0.1)
    mix.voice(VOICE, T0)
    for i, (n, dt, pan) in enumerate(((1, -0.25, -0.95), (2, -0.05, 0.95), (3, 0.3, -0.6))):
        mix.whisper(n, TT + dt, 0.5, pan)
    mix.whisper(2, 9.8, 0.14, -0.7)
    mix.hit(TT, 0.4, 42)
    mix.silence(TT - 0.05, TT + 0.35, 0.35)
    mix.heart(9.0, 18.6, 0.04, 0.3, 54, 104)
    mix.sub(14.5, 18.6, 38, 0.16)
