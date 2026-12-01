"""Final triste de Sombra del Bosque (video).

1. La puerta de luz: Tommy la sostiene, Alex lo manda a casa y se queda en su lugar.
2. Amanecer: Tommy sale del bosque. Entre los pinos, un chico alto con sudadera verde junto al Esbelto.
3. 'Veinte anos despues'.
4. La casa: el hijo de Tommy dibuja al chico alto. Tommy lo ve y da las gracias.
5. Por la ventana, una lucecita parpadea dos veces entre los pinos.
6. Titulo.
Voces: e_1 .. e_7 (ver tools/generar_voces.py).
"""
import math
import cv2
import numpy as np
import engine as E
import figures as F
import mixlib
from engine import W, H, FPS
from scenelib import ForestShot, lerp, band

D = {k: mixlib.voice_dur(k) for k in ("e_1", "e_2", "e_3", "e_4", "e_5", "e_6", "e_7")}
GOLD = (255, 238, 196)


def sm(x):
    return E.smooth(x)


def with_alpha(f, alpha, fn):
    """Dibuja con fn(f) pero mezclado a `alpha` (para aparecer y desaparecer)."""
    if alpha <= 0.01:
        return
    tmp = f.copy()
    fn(tmp)
    f[:] = f * (1 - alpha) + tmp * alpha


# ======================================================================= 1. la puerta
class Puerta(ForestShot):
    seed = 90
    moon = None
    sky = ((4, 5, 14), (18, 22, 40))
    far_col = (10, 13, 24)
    mid_col = (6, 8, 14)
    near_col = (2, 2, 4)
    fog_col = (96, 92, 100)
    ground = ((26, 28, 34), (8, 9, 12))
    flies = 5
    fade_out = 0.9
    drift = 1.2

    def setup(self):
        self.a1 = 0.9
        self.a2 = self.a1 + D["e_1"] + 0.8
        self.a3 = self.a2 + D["e_2"] + 0.8
        self.a4 = self.a3 + D["e_3"] + 0.9
        self.dur = self.a4 + D["e_4"] + 1.6
        self.DX = 735
        a3 = self.a3
        self.ax = ([0, 0.3, 6.2, self.dur], [120, 120, 470, 470])
        self.tx = ([0, a3 + 0.3, a3 + 3.0, a3 + 5.2, a3 + 7.8, self.dur], [735, 735, 548, 548, 722, 722])

    def door_w(self, t):
        a2, a3, a4 = self.a2, self.a3, self.a4
        w = 124.0
        w -= 20 * sm((t - a2 - 2.0) / 3.0)
        if t > a4 + 0.6:
            w *= 1 - sm((t - a4 - 0.6) / 2.6)
        return max(0.0, w)

    def door(self, f, t):
        w = self.door_w(t)
        if w < 2:
            return 0.0
        k = w / 124.0
        cx, base, h = self.DX, 486, 290
        fl = 0.94 + 0.06 * math.sin(t * 9) + (0.2 * math.sin(t * 31) if self.a2 + 2 < t < self.a3 else 0)
        m = np.zeros((H, W), np.uint8)
        cv2.rectangle(m, (int(cx - w / 2), int(base - h + w / 2)), (int(cx + w / 2), int(base)), 255, -1, cv2.LINE_AA)
        cv2.ellipse(m, (int(cx), int(base - h + w / 2)), (int(w / 2), int(w / 2)), 0, 180, 360, 255, -1, cv2.LINE_AA)
        mk = cv2.GaussianBlur(m, (0, 0), 2.2).astype(np.float32) / 255.0
        E.glow(f, cx, base - h / 2, 420, (255, 214, 150), 0.55 * k * fl)
        E.glow(f, cx, base - 20, 300, (255, 230, 180), 0.5 * k * fl)
        for off in (-0.16, -0.08, 0.0, 0.07, 0.15):
            E.cone(f, cx - 10, base - h * 0.45, math.pi + off, 640, 0.045, (255, 226, 170), 0.20 * k * fl)
        E.cone(f, cx - 20, base - 8, math.pi + 0.03, 560, 0.30, (255, 220, 160), 0.34 * k * fl)
        E.paint(f, mk, GOLD, 1.0)
        # arbol retorcido que enmarca la puerta
        tr = (3, 4, 7)
        L, R = cx - w / 2, cx + w / 2
        cv2.fillPoly(f, [np.array([(L - 72, base + 6), (L - 10, base + 6), (L + 4, base - h + 20), (L - 34, base - h - 36), (L - 58, base - h * 0.5)], np.int32)], tr, lineType=cv2.LINE_AA)
        cv2.fillPoly(f, [np.array([(R + 10, base + 6), (R + 76, base + 6), (R + 56, base - h * 0.5), (R + 40, base - h - 36), (R - 4, base - h + 20)], np.int32)], tr, lineType=cv2.LINE_AA)
        cv2.polylines(f, [np.array([(L - 34, base - h - 36), (cx - 20, base - h - 62), (R + 40, base - h - 36)], np.int32)], False, tr, 12, cv2.LINE_AA)
        for sx in (-1, 1):
            bx = L - 30 if sx < 0 else R + 30
            cv2.line(f, (int(bx), int(base - h * 0.62)), (int(bx + sx * 62), int(base - h * 0.8)), tr, 8, cv2.LINE_AA)
        return k * fl

    def actors(self, f, t):
        a3, a4 = self.a3, self.a4
        kd = self.door(f, t)
        # Alex
        ax = float(np.interp(t, *self.ax))
        moving = t < 6.2
        turned = t > a4 - 0.1
        fa = -1 if turned else 1
        beckon = 0.0
        if a3 + 3.0 <= t <= a3 + 5.4:           # abrazo
            arm = (0.75, 0.95)
        elif a3 + 5.4 < t < a4 - 0.2:           # lo manda a la puerta
            arm = (0.95, 0.15)
        elif turned:
            arm = (0.25, 0.25)
        else:
            arm = (0.5, 0.45)
        hand = F.person_side(f, ax, 490, 1.55, fa, F.ALEX, t=t, walk=moving, arm_front=arm, lean=0.2 if moving else 0.0,
                             shadow=False)
        # linterna (se apaga al final)
        if not (a3 + 3.0 <= t <= a4 - 0.2):
            on = 1.0 - sm((t - (self.dur - 1.6)) / 0.8)
            ang = 0.05 if fa == 1 else math.pi - 0.04
            E.cone(f, hand[0], hand[1], ang, 360, 0.15, (200, 205, 170), 0.55 * on)
            E.glow(f, hand[0], hand[1], 24, (230, 230, 190), 0.6 * on)
        # Tommy
        tx = float(np.interp(t, *self.tx))
        tmov = (a3 + 0.3 < t < a3 + 3.0) or (a3 + 5.2 < t < a3 + 7.8)
        ft = 1 if t > a3 + 4.6 else -1
        if t < a3 + 0.3:
            tarm = (1.25 + 0.25 * math.sin(t * 5), 0.5)       # le hace senas: ven
        elif a3 + 3.0 <= t <= a3 + 5.4:
            tarm = (0.75, 0.95)
        else:
            tarm = (0.1, 0.15)
        if t < a3 + 7.8 + 0.01 or t < self.dur:
            near = sm((tx - 640) / 80.0) if tx > 640 else 0.0
            vis = 1.0 if t < a4 + 0.9 else 1 - sm((t - a4 - 0.9) / 1.2)
            with_alpha(f, vis, lambda g: F.person_side(g, tx, 490, 1.12, ft, F.TOMMY, t=t, walk=tmov, arm_front=tarm, shadow=False, cap=True))
            if near > 0:
                E.glow(f, tx, 430, 100, (255, 240, 200), 1.2 * near * vis)
        # las sombras, detras de Alex
        if t > self.a2 + 2.0:
            al = 0.6 * sm((t - self.a2 - 2.0) / 5.0)
            for i, (sx, sc, sa) in enumerate(((70, 1.05, 0.55), (170, 0.92, 0.45), (260, 0.82, 0.35))):
                E.slender(f, sx + 6 * math.sin(t * 0.7 + i), 470, sc, al * sa * 1.6)
        # al cerrarse la puerta, queda solo la linterna
        if t > a4 + 0.4:
            E.glow(f, ax, 400, 150, (150, 150, 130), 0.18 * (1 - sm((t - a4 - 2.5) / 1.5)))

    def cam(self, t):
        k = sm(t / self.dur)
        return lerp(1.0, 1.12, k), lerp(0.52, 0.5, k), 0.56


# ======================================================================= 2. amanecer
class Amanecer(ForestShot):
    seed = 120
    sky = ((46, 58, 100), (255, 190, 130))
    moon = (512, 372, 440)
    moon_col = (255, 196, 120)
    far_col = (96, 78, 92)
    mid_col = (48, 40, 58)
    near_col = (10, 9, 16)
    fog_col = (255, 200, 150)
    ground = ((120, 98, 96), (34, 28, 36))
    flies = 0
    use_edge = True
    ground_y = 440

    def setup(self):
        self.stars = []
        self.t_in = 0.9
        self.t_end = self.t_in + D["e_5"]
        self.dur = self.t_end + 1.6

    def back(self, f, t):
        # el chico alto y el Esbelto entre los pinos, solo al final
        al = sm((t - (self.t_in + 7.0)) / 2.5)
        if al > 0:
            def fn(g):
                F.alex_back(g, 640, 440, 0.8, 0, walk=False, pal=dict(F.ALEX, hoodie=(26, 40, 32), hoodie_hi=(34, 52, 40),
                            hoodie_lo=(18, 28, 22), hair=(14, 12, 12), hair_hi=(22, 18, 18), pants=(16, 18, 26), bag=(16, 18, 24)), shadow=False)
                E.slender(g, 700, 440, 1.0, 0.7)
            with_alpha(f, al * 0.85, fn)
            E.glow(f, 664, 376, 8, (255, 240, 190), 0.9 * al * (0.6 + 0.4 * math.sin(t * 3)))

    def actors(self, f, t):
        x = float(np.interp(t, [0, 1.2, self.t_in + 8.5, self.dur], [820, 820, 330, 300]))
        mov = 1.2 < t < self.t_in + 8.5
        F.person_side(f, x, 484, 0.95, -1, F.TOMMY, t=t, walk=mov, arm_front=(0.12, 0.2), shadow=False, cap=True)

    def front(self, f, t):
        for off in np.linspace(-0.9, 0.9, 7):
            E.cone(f, 512, 372, -math.pi / 2 + off, 520, 0.05, (255, 214, 150), 0.12)

    def cam(self, t):
        k = sm(t / self.dur)
        return lerp(1.0, 1.08, k), lerp(0.5, 0.58, k), 0.55


# ======================================================================= 3. tarjetas
class Tarjeta:
    grain = 0.02

    def __init__(self, dur, text, size=34, y=262, fade=0.9, sub=None):
        self.dur, self.text, self.size, self.y, self.fade_in, self.fade_out, self.sub = dur, text, size, y, fade, fade, sub

    def frame(self, t):
        f = np.zeros((H, W, 3), np.float32)
        a = sm((t - 0.5) / 1.0) * (1 - sm((t - (self.dur - 1.1)) / 0.9))
        E.put_text(f, self.text, self.y, self.size, a, True)
        if self.sub:
            E.put_text(f, self.sub, self.y + 70, 22, a * 0.8, True, (170, 166, 156))
        return f


class Titulo(Tarjeta):
    def frame(self, t):
        f = np.zeros((H, W, 3), np.float32)
        a = sm((t - 0.8) / 1.6) * (1 - sm((t - (self.dur - 1.0)) / 0.9))
        title = "SOMBRA DEL BOSQUE"
        shown = len(title) if t > 3.2 else int(max(0, t - 0.8) * 9)
        E.put_text(f, " ".join(title[:shown]), 236, 40, a if t > 0.8 else 0, False, (226, 220, 206))
        E.put_text(f, "FIN", 330, 20, sm((t - 2.6) / 1.2) * (1 - sm((t - (self.dur - 1.0)) / 0.9)) * 0.7, False, (150, 146, 140))
        return f


# ======================================================================= 4. la casa
class Casa:
    """Cuarto con luz de la tarde. Varias vistas segun `mode`: kid | papel | ventana."""
    def __init__(self, mode, dur):
        self.mode, self.dur = mode, dur
        self.fade_in, self.fade_out = 0.8, 0.8
        self.pines = E.pines(260, 180, 60, 140, 7, 22, h=240)
        self.fog = E.noise(W, H, 5)
        if mode == "papel":
            self.grain = 0.02
        rng = np.random.default_rng(4)
        self.jit = rng.standard_normal((600, 2)) * 1.2

    # --- el dibujo de crayon (hecho con trazos temblorosos)
    def crayon(self, f, p0, p1, col, th, k=0):
        n = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 7))
        pts = []
        for i in range(n + 1):
            u = i / n
            j = self.jit[(k * 37 + i) % 600]
            pts.append((p0[0] + (p1[0] - p0[0]) * u + j[0], p0[1] + (p1[1] - p0[1]) * u + j[1]))
        cv2.polylines(f, [np.array(pts, np.int32)], False, col, th, cv2.LINE_AA)

    def papel(self, t):
        f = E.vgrad((236, 226, 196), (214, 200, 170))
        # hojas del papel y textura
        f += (np.random.default_rng(2).standard_normal((H, W, 1)) * 5).astype(np.float32)
        # arboles de crayon, verde oscuro
        for i, x in enumerate(range(40, W, 78)):
            hgt = 150 + (i * 37) % 60
            for lv in range(4):
                yy = 470 - lv * hgt * 0.22
                ww = 34 - lv * 7
                self.crayon(f, (x - ww, yy), (x, yy - hgt * 0.3), (40, 78, 52), 5, i * 7 + lv)
                self.crayon(f, (x, yy - hgt * 0.3), (x + ww, yy), (40, 78, 52), 5, i * 9 + lv)
                self.crayon(f, (x - ww, yy), (x + ww, yy), (40, 78, 52), 5, i * 5 + lv)
        cv2.line(f, (0, 482), (W, 482), (90, 120, 70), 6, cv2.LINE_AA)
        # el chico alto de sudadera verde con linterna
        gx, gy = 512, 470
        col_h = (46, 132, 74)
        self.crayon(f, (gx - 14, gy), (gx - 18, gy - 100), (40, 52, 110), 12, 1)
        self.crayon(f, (gx + 14, gy), (gx + 20, gy - 100), (40, 52, 110), 12, 2)
        cv2.fillPoly(f, [np.array([(gx - 38, gy - 100), (gx + 38, gy - 100), (gx + 30, gy - 230), (gx - 30, gy - 230)], np.int32)], col_h, cv2.LINE_AA)
        for i in range(5):
            self.crayon(f, (gx - 34 + i * 16, gy - 104), (gx - 30 + i * 14, gy - 226), (36, 110, 62), 4, 20 + i)
        cv2.circle(f, (gx, gy - 262), 30, (232, 188, 150), -1, cv2.LINE_AA)
        self.crayon(f, (gx - 28, gy - 276), (gx + 28, gy - 282), (60, 40, 30), 10, 33)
        self.crayon(f, (gx + 30, gy - 218), (gx + 90, gy - 190), col_h, 11, 41)
        cv2.circle(f, (gx + 96, gy - 188), 10, (232, 188, 150), -1, cv2.LINE_AA)
        # linterna amarilla y su luz
        cv2.rectangle(f, (gx + 100, gy - 196), (gx + 126, gy - 180), (60, 60, 60), -1, cv2.LINE_AA)
        cv2.fillPoly(f, [np.array([(gx + 128, gy - 190), (gx + 360, gy - 252), (gx + 360, gy - 130)], np.int32)], (196, 232, 250), cv2.LINE_AA)
        self.crayon(f, (gx - 36, gy - 226), (gx - 66, gy - 150), col_h, 11, 44)
        # sol y letras de crayon
        cv2.circle(f, (110, 120), 34, (60, 190, 240), -1, cv2.LINE_AA)
        E.put_text(f, "mi amigo del bosque", 500, 22, 0.9, True, (50, 60, 150))
        return f

    def frame(self, t):
        if self.mode == "papel":
            k = sm(t / self.dur)
            f = self.papel(t)
            f = E.camera(f, zoom=lerp(1.0, 1.35, k), cx=lerp(0.5, 0.52, k), cy=lerp(0.5, 0.4, k))
            vig = np.clip(1.0 - 0.0 * f, 0, 1)
            f *= 0.82      # luz tibia de la tarde
            return f
        f = E.vgrad((104, 74, 52), (82, 58, 44))
        f[430:] = E.vgrad((70, 48, 34), (36, 25, 20), W, H - 430)
        for x in range(0, W, 64):
            cv2.line(f, (x, 430), (x - 30, H), (50, 34, 26), 1, cv2.LINE_AA)
        # ventana de la derecha con el bosque y el cielo dorado
        wx0, wy0, wx1, wy1 = 640, 110, 940, 370
        sky = E.vgrad((250, 200, 130), (196, 130, 100), wx1 - wx0, wy1 - wy0)
        f[wy0:wy1, wx0:wx1] = sky
        m = np.zeros((wy1 - wy0, wx1 - wx0), np.float32)
        pn = E.pines(wx1 - wx0, wy1 - wy0 - 6, 60, 120, 9, 20, h=wy1 - wy0)
        E.paint(f[wy0:wy1, wx0:wx1], pn, (60, 40, 52), 1.0)
        cv2.rectangle(f, (wx0 - 8, wy0 - 8), (wx1 + 8, wy1 + 8), (40, 28, 22), 8, cv2.LINE_AA)
        cv2.line(f, ((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1), (40, 28, 22), 6, cv2.LINE_AA)
        E.glow(f, 790, 240, 380, (255, 200, 120), 0.45)
        E.cone(f, 760, 260, math.pi - 0.1, 620, 0.32, (255, 200, 130), 0.30)
        return self.kid(f, t) if self.mode == "kid" else self.ventana(f, t)

    def kid(self, f, t):
        d6 = D["e_6"]
        F.person_side(f, 392, 478, 1.4, 1, F.TOMMY, t=t, arm_front=(0.55 + 0.08 * math.sin(t * 7), 0.15), head_tilt=1.0, shadow=False)
        # mesa tapa las piernas
        cv2.rectangle(f, (200, 420), (590, 436), (72, 50, 34), -1, cv2.LINE_AA)
        cv2.rectangle(f, (212, 436), (578, 480), (50, 34, 24), -1, cv2.LINE_AA)
        cv2.rectangle(f, (224, 480), (240, 508), (40, 28, 20), -1, cv2.LINE_AA)
        cv2.rectangle(f, (550, 480), (566, 508), (40, 28, 20), -1, cv2.LINE_AA)
        cv2.fillPoly(f, [np.array([(330, 420), (470, 420), (484, 430), (318, 430)], np.int32)], (232, 222, 190), cv2.LINE_AA)
        E.glow(f, 400, 420, 120, (255, 200, 130), 0.14)
        E.cone(f, 820, 420, math.pi + 0.02, 440, 0.2, (255, 190, 120), 0.12)
        # el papa de pie junto a la ventana, de espaldas a nosotros: solo su silueta
        F.person_side(f, 720, 500, 1.75, -1, dict(F.ALEX, hoodie=(70, 74, 92), hoodie_hi=(100, 106, 128), hoodie_lo=(46, 48, 62),
                      hair=(78, 70, 66), hair_hi=(120, 110, 100), bag=None), t=0, arm_front=(0.12, 0.3), shadow=False)
        return f

    def ventana(self, f, t):
        # primer plano: Tommy adulto, a contraluz, con la mano en la boca; afuera, los pinos y la lucecita
        f[:] = E.vgrad((250, 198, 130), (150, 104, 92))
        pn = E.pines(W + 100, 400, 100, 210, 14, 26)
        E.paint(f, pn[:, :W], (60, 40, 52), 1.0)
        dusk = sm((t - 1.0) / 5.0)
        f *= (1 - 0.45 * dusk)
        f[400:] = E.vgrad((44, 32, 38), (14, 12, 16), W, H - 400)
        # los dos blinks
        for tb in (self.dur - 2.6, self.dur - 1.6):
            b = max(0.0, 1 - abs(t - tb) / 0.28)
            if b > 0:
                E.glow(f, 640, 330, 26, (255, 246, 200), 1.4 * b)
                cv2.circle(f, (640, 330), 3, (255, 250, 220), -1, cv2.LINE_AA)
        # cortinas y marco
        cv2.rectangle(f, (0, 0), (W, H), (30, 20, 16), 70, cv2.LINE_AA)
        cv2.line(f, (W // 2 - 300, 0), (W // 2 - 300, H), (30, 20, 16), 10, cv2.LINE_AA)
        # Tommy de frente a la ventana, de perfil, a contraluz
        sil = dict(F.ALEX, hoodie=(18, 16, 22), hoodie_hi=(30, 26, 34), hoodie_lo=(12, 10, 14), hair=(16, 14, 16), hair_hi=(30, 28, 30),
                   pants=(14, 12, 16), bag=None)
        F.person_side(f, 330, 560, 2.5, 1, sil, t=0, arm_front=(0.6, 2.4), head_tilt=0.6, shadow=False)
        return f


# ======================================================================= peliculas
A = Puerta()
B = Amanecer()
C1 = Tarjeta(3.8, "Veinte años después")
K = Casa("kid", 0.9 + D["e_6"] + 1.0)
P = Casa("papel", 0.8 + 6.4)
V = Casa("ventana", 0.8 + (D["e_7"] - 6.4) + 4.0)
FT = Titulo(5.0, "")
SHOTS = [A, B, C1, K, P, V, FT]


def _starts():
    out, s = [], 0.0
    for sh in SHOTS:
        out.append(s)
        s += sh.dur
    return out


_ST = _starts()
SUBS = [
    (_ST[0] + A.a1, _ST[0] + A.a1 + D["e_1"], "Alex... la puerta ya se abre.\nCruza. Yo te la sostengo."),
    (_ST[0] + A.a2, _ST[0] + A.a2 + D["e_2"], "Se abre una sola vez.\nY solo para uno."),
    (_ST[0] + A.a3, _ST[0] + A.a3 + D["e_3"], "Tú vas a casa, Tommy.\nDile a papá que no tuve miedo."),
    (_ST[0] + A.a4, _ST[0] + A.a4 + D["e_4"], "¡Alex! ¡No!\n¡Alex!"),
    (_ST[1] + B.t_in, _ST[1] + B.t_end, "Esa mañana, Tommy salió del bosque. El bosque guardó silencio.\nY yo... aprendí a no tener miedo."),
    (_ST[3] + 0.9, _ST[3] + 0.9 + D["e_6"], "Papá, mira.\nDibujé al señor que me cuida."),
    (_ST[4] + 0.8, _ST[4] + 0.8 + D["e_7"], "Es un niño... alto.\nCon sudadera verde.  Gracias, Alex."),
]
STILLS = [(0, 4.0), (0, 8.5), (0, 15.5), (0, 19.8), (0, 23.0), (1, 6.0), (1, 11.5), (3, 3.0), (4, 3.0), (5, 3.5), (5, 7.0), (6, 3.8)]


def pluck(mix, at, f, gain=0.08, dur=2.4):
    n = int(dur * mixlib.SR)
    tt = np.arange(n) / mixlib.SR
    s = (np.sin(2 * math.pi * f * tt) + 0.35 * np.sin(2 * math.pi * 2 * f * tt) + 0.12 * np.sin(2 * math.pi * 3 * f * tt)) * np.exp(-tt / 0.9)
    s *= np.minimum(1, tt / 0.008)
    mix.place(mix.music, s.astype(np.float32), at, gain, 0.0)


def birds(mix, a, b, gain=0.05):
    r = np.random.default_rng(5)
    t = a
    while t < b:
        n = int(0.14 * mixlib.SR)
        tt = np.arange(n) / mixlib.SR
        f0 = r.uniform(2400, 4200)
        s = np.sin(2 * math.pi * (f0 * tt + 3000 * tt ** 2)) * np.sin(math.pi * tt / 0.14)
        mix.place(mix.music, s.astype(np.float32), t, gain, r.uniform(-0.8, 0.8))
        t += r.uniform(0.5, 1.8)


def audio(mix, starts):
    s0, s1, s2, s3, s4, s5, s6 = starts
    # --- 1. la puerta
    mix.ambience(0.14)
    mix.wind(0.1)
    mix.pad([(0, 0), (4, 0.05), (s0 + A.a3, 0.10), (s0 + A.a4, 0.14), (s0 + A.dur, 0.0), (s1 + 2, 0.06), (s1 + 12, 0.08), (s2, 0.0),
             (s3 + 2, 0.05), (s5 + 3, 0.09), (s6 + 2, 0.06), (s6 + 5, 0)], master=1.0)
    mix.tone(s0 + 0.2, s0 + A.a4 + 0.4, 330, 3, 0.02, 0.4)
    mix.voice("e_1", s0 + A.a1, 1.0, pan=0.25)
    mix.steps([s0 + 0.5 + k * 0.46 for k in range(13) if 0.5 + k * 0.46 < 6.2], 0.1, 0.3, -0.8, -0.1)
    mix.voice("e_2", s0 + A.a2)
    mix.whisper(3, s0 + A.a2 + 2.5, 0.22, -0.7)
    mix.heart(s0 + A.a2, s0 + A.a4, 0.04, 0.2, 58, 84)
    mix.voice("e_3", s0 + A.a3)
    mix.steps([s0 + A.a3 + 0.5 + k * 0.5 for k in range(5)], 0.08, 0.14, 0.5, 0.0)
    mix.steps([s0 + A.a3 + 5.5 + k * 0.5 for k in range(5)], 0.08, 0.1, 0.0, 0.7)
    mix.place(mix.fx, mixlib.band_noise(int(0.9 * mixlib.SR), 300, 2000) * np.sin(np.linspace(0, math.pi, int(0.9 * mixlib.SR))) ** 2, s0 + A.a3 + 3.0, 0.12)
    pluck(mix, s0 + A.a3 + 8.2, 880, 0.12, 3.0)
    mix.voice("e_4", s0 + A.a4, 1.0, pan=-0.2)
    mix.riser(s0 + A.a4 + 0.2, s0 + A.a4 + 2.8, 0.25, 600, 120)
    mix.hit(s0 + A.a4 + 3.1, 0.7, 42)
    mix.silence(s0 + A.a4 + 3.0, s0 + A.dur, 0.25)
    # --- 2. amanecer
    birds(mix, s1 + 0.4, s1 + B.t_in + 6, 0.05)
    mix.voice("e_5", s1 + B.t_in)
    for i, n in enumerate((440.0, 523.25, 659.25, 587.33, 523.25, 440.0)):
        pluck(mix, s1 + B.t_in + 0.3 + i * 1.7, n * 0.5, 0.07, 3.2)
    mix.steps([s1 + 1.4 + k * 0.52 for k in range(15)], 0.05, 0.05, 0.6, -0.5)
    mix.whisper(1, s1 + B.t_in + 7.5, 0.2, 0.6)
    # --- 3. veinte años
    mix.silence(s2 + 0.2, s2 + 3.4, 0.2)
    # --- 4. la casa
    mix.place(mix.music, mixlib.band_noise(int(s4 - s3) * mixlib.SR + 1, 80, 300) * 0.05, s3, 1.0)
    for k in range(7):
        n = int(0.5 * mixlib.SR)
        mix.place(mix.fx, mixlib.band_noise(n, 2500, 8000) * np.sin(np.linspace(0, math.pi, n)) ** 2, s3 + 1.0 + k * 0.5, 0.03, 0.0)
    mix.voice("e_6", s3 + 0.9, 1.0)
    for i, n in enumerate((392.0, 440.0, 523.25, 440.0, 392.0)):
        pluck(mix, s4 + 0.4 + i * 1.5, n, 0.08, 3.0)
    mix.voice("e_7", s4 + 0.8, 1.0, pan=-0.1)
    for i, n in enumerate((329.63, 392.0, 440.0, 523.25, 440.0)):
        pluck(mix, s5 + 0.2 + i * 1.6, n, 0.07, 3.4)
    # --- 5. la lucecita
    for tb in (V.dur - 2.6, V.dur - 1.6):
        pluck(mix, s5 + tb - 0.05, 1318.5, 0.09, 1.6)
    mix.heart(s5 + V.dur - 3.6, s5 + V.dur - 1.0, 0.03, 0.05, 60, 60)
    # --- 6. titulo
    mix.hit(s6 + 0.9, 0.4, 48)
    pluck(mix, s6 + 1.0, 220.0, 0.1, 4.0)
    pluck(mix, s6 + 1.1, 329.63, 0.07, 4.0)

