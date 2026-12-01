"""Final bueno de Sombra del Bosque (video): LA CAJA DE MUSICA.

1. La puerta (llegada): la puerta de luz es angosta; Alex saca la caja de musica de Tommy.
2. La caja (primer plano): le da cuerda y suena la melodia.
3. La puerta (se ensancha): las sombras ladean la cabeza, la luz inunda todo, cruzan de la mano.
4. Amanecer: salen del bosque; el papa corre hacia ellos; abrazo.
5. Cierre: la caja abierta sobre una piedra, niebla, luciernagas; el Esbelto, lejos, escuchando.
6. Titulo: SOMBRA DEL BOSQUE / FINAL: LA CAJA DE MUSICA.
Voces: g_1 .. g_5 (ya existen en public/audio/voz).
"""
import math
import cv2
import numpy as np
import engine as E
import figures as F
import mixlib
import menu_music
from engine import W, H, FPS
from scenelib import ForestShot, lerp

D = {k: mixlib.voice_dur(k) for k in ("g_1", "g_2", "g_3", "g_4", "g_5")}
GOLD = (255, 238, 196)
SKIN_LIT = (176, 138, 110)


def sm(x):
    return E.smooth(x)


def ramp(t, keys, vals):
    return float(np.interp(t, keys, vals))


# La melodia de Tommy (mismas notas que menu_music.py 'tema'), mas junta para el video.
MELO = [(0.0, 440.0), (1.0, 523.25), (2.0, 659.25), (3.3, 587.33), (4.4, 523.25), (5.8, 440.0),
        (8.0, 392.0), (9.0, 440.0), (10.0, 523.25), (11.3, 440.0), (12.8, 329.63), (15.0, 440.0)]
# Cierre: lenta, con huecos; hay un silencio antes de la ultima frase
MELO_END = [(0.7, 440.0), (1.5, 523.25), (2.3, 659.25), (5.0, 587.33), (6.4, 523.25), (8.0, 440.0), (9.4, 220.0)]


# ======================================================================= utilidades de dibujo
def rr(f, x0, y0, x1, y1, r, col):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    r = int(max(1, min(r, (x1 - x0) // 2, (y1 - y0) // 2)))
    cv2.rectangle(f, (x0 + r, y0), (x1 - r, y1), col, -1, cv2.LINE_AA)
    cv2.rectangle(f, (x0, y0 + r), (x1, y1 - r), col, -1, cv2.LINE_AA)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        cv2.circle(f, (cx, cy), r, col, -1, cv2.LINE_AA)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def draw_box(f, cx, cy, w, lid=1.0, key=0.0, glow=0.0, t=0.0):
    """Caja de musica de madera con llave de laton. cx,cy = centro del cuerpo; w = ancho."""
    s = w / 300.0
    h, d = 0.40 * w, 0.20 * w
    x0, x1 = cx - w / 2, cx + w / 2
    yt, yb = cy - h / 2, cy + h / 2
    wood, wood_hi, wood_lo = (128, 80, 46), (178, 120, 70), (84, 50, 30)
    brass, brass_hi, brass_lo = (214, 172, 78), (255, 232, 150), (146, 108, 44)
    if glow > 0:
        E.glow(f, cx, cy - d / 2, int(0.95 * w), (255, 212, 140), 0.55 * glow)
    cv2.ellipse(f, (int(cx), int(yb + 4 * s)), (int(0.56 * w), max(2, int(0.05 * w))), 0, 0, 360, (12, 10, 12), -1, cv2.LINE_AA)
    bl, br = (x0 + 0.05 * w, yt - d), (x1 - 0.05 * w, yt - d)
    is_open = lid > 0.04
    if is_open:
        lh = lid * 0.34 * w
        tl, tr = (bl[0] - 0.015 * w * lid, bl[1] - lh), (br[0] + 0.015 * w * lid, br[1] - lh)
        cv2.fillPoly(f, [np.array([bl, br, tr, tl], np.int32)], wood_lo, cv2.LINE_AA)
        g = 0.035 * w
        cv2.fillPoly(f, [np.array([(bl[0] + g, bl[1] - g), (br[0] - g, br[1] - g), (tr[0] - g, tr[1] + g), (tl[0] + g, tl[1] + g)], np.int32)],
                     (122, 40, 50), cv2.LINE_AA)
        cv2.line(f, (int(tl[0] + 2 * g), int(tl[1] + 1.6 * g)), (int(tr[0] - 2 * g), int(tr[1] + 1.6 * g)), (176, 78, 88), max(1, int(2 * s)), cv2.LINE_AA)
        cv2.ellipse(f, (int(cx), int((bl[1] + tl[1]) / 2)), (int(0.07 * w), int(0.045 * w)), 0, 0, 360, brass, -1, cv2.LINE_AA)
        cv2.ellipse(f, (int(cx - 0.015 * w), int((bl[1] + tl[1]) / 2 - 0.01 * w)), (int(0.03 * w), int(0.015 * w)), 0, 0, 360, brass_hi, -1, cv2.LINE_AA)
    top = np.array([(x0 + 0.03 * w, yt), (x1 - 0.03 * w, yt), br, bl], np.int32)
    cv2.fillPoly(f, [top], (46, 28, 22) if is_open else (156, 104, 60), cv2.LINE_AA)
    if is_open:
        # cilindro con puas y peine de laton
        cyl = yt - d * 0.52
        rr(f, x0 + 0.09 * w, cyl - 0.032 * w, x1 - 0.09 * w, cyl + 0.032 * w, 0.03 * w, brass_lo)
        cv2.line(f, (int(x0 + 0.11 * w), int(cyl - 0.016 * w)), (int(x1 - 0.11 * w), int(cyl - 0.016 * w)), brass_hi, max(1, int(2 * s)), cv2.LINE_AA)
        for i in range(26):
            px = x0 + 0.12 * w + i * (0.76 * w / 25)
            py = cyl + 0.024 * w * math.sin(i * 1.7 + t * 2.4)
            cv2.circle(f, (int(px), int(py)), max(1, int(1.3 * s)), (255, 240, 180), -1, cv2.LINE_AA)
        ty0 = yt - d * 0.34
        for i in range(25):
            px = x0 + 0.12 * w + i * (0.76 * w / 24)
            ln = (0.062 - 0.040 * i / 24) * w
            cv2.line(f, (int(px), int(ty0)), (int(px), int(ty0 + ln)), brass, max(1, int(1.8 * s)), cv2.LINE_AA)
    else:
        cv2.line(f, (int(x0 + 0.05 * w), int(yt - d * 0.5)), (int(x1 - 0.05 * w), int(yt - d * 0.5)), wood_hi, max(1, int(2 * s)), cv2.LINE_AA)
    # cuerpo
    rr(f, x0, yt, x1, yb, 0.05 * w, wood)
    rr(f, x0, yb - 0.09 * h, x1, yb, 0.05 * w, wood_lo)
    cv2.line(f, (int(x0 + 0.04 * w), int(yt + 1.5 * s)), (int(x1 - 0.04 * w), int(yt + 1.5 * s)), wood_hi, max(1, int(3 * s)), cv2.LINE_AA)
    for k in (0.3, 0.55, 0.75):
        cv2.line(f, (int(x0 + 0.04 * w), int(yt + k * h)), (int(x1 - 0.04 * w), int(yt + k * h + 1.5 * s)), shade(wood, 0.82), 1, cv2.LINE_AA)
    rr(f, x0 + 0.08 * w, yt + 0.2 * h, x1 - 0.08 * w, yb - 0.22 * h, 0.03 * w, shade(wood, 0.78))
    rr(f, x0 + 0.09 * w, yt + 0.24 * h, x1 - 0.09 * w, yb - 0.26 * h, 0.025 * w, shade(wood, 1.06))
    # esquineros de laton y pies
    for xx in (x0, x1 - 0.07 * w):
        rr(f, xx, yt, xx + 0.07 * w, yt + 0.16 * h, 0.02 * w, brass)
        rr(f, xx, yb - 0.16 * h, xx + 0.07 * w, yb, 0.02 * w, brass_lo)
    if not is_open:
        cv2.circle(f, (int(cx), int(yt + 0.12 * h)), max(2, int(0.035 * w)), brass, -1, cv2.LINE_AA)
        cv2.circle(f, (int(cx - 0.01 * w), int(yt + 0.1 * h)), max(1, int(0.012 * w)), brass_hi, -1, cv2.LINE_AA)
    # llave: sale por el costado derecho, el mango gira
    kx, ky = x1 + 0.10 * w, cy + 0.02 * h
    c, sn = abs(math.cos(key)), abs(math.sin(key))
    rr(f, x1 - 0.005 * w, ky - 0.05 * w, x1 + 0.03 * w, ky + 0.05 * w, 0.015 * w, brass_lo)
    cv2.line(f, (int(x1 + 0.02 * w), int(ky)), (int(kx), int(ky)), brass, max(2, int(0.05 * w)), cv2.LINE_AA)
    half = 0.13 * w * c + 0.02 * w
    cv2.line(f, (int(kx), int(ky - half)), (int(kx), int(ky + half)), brass, max(2, int(0.045 * w)), cv2.LINE_AA)
    wing = (0.02 + 0.045 * sn) * w
    for sg in (-1, 1):
        cv2.ellipse(f, (int(kx), int(ky + sg * half)), (max(1, int(wing)), max(1, int(0.05 * w))), 0, 0, 360, brass, -1, cv2.LINE_AA)
        cv2.ellipse(f, (int(kx - 0.01 * w), int(ky + sg * half - 0.012 * w)), (max(1, int(wing * 0.5)), max(1, int(0.02 * w))), 0, 0, 360, brass_hi, -1, cv2.LINE_AA)


def soft_slender(f, x, ground, sc, al, blur=2.8, bend=0.0):
    """El Esbelto, borroso y a veces ladeado (nunca nitido)."""
    if al <= 0.01:
        return
    g = f.copy()
    E.slender(g, x, ground, sc, al)
    x0, x1 = max(0, int(x - 150)), min(W, int(x + 150))
    y0, y1 = max(0, int(ground - 260 * sc)), min(H, int(ground + 8))
    if x1 <= x0 or y1 <= y0:
        return
    d = (g - f)[y0:y1, x0:x1].copy()
    if abs(bend) > 0.5:
        hh, ww = d.shape[:2]
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        u = np.clip((ground - (yy + y0)) / (230 * sc), 0, 1)
        d = cv2.remap(d, xx - bend * u ** 2.2, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    d = cv2.GaussianBlur(d, (0, 0), blur)
    f[y0:y1, x0:x1] += d


# ======================================================================= 1 y 3. la puerta
T_WALK0, T_WALK1 = 0.3, 3.4
T_BOX, T_CUT = 4.2, 5.2          # fin de la toma 1 (corte a la caja)
T_SHAD = 5.6                      # las sombras ladean la cabeza
T_OPEN0, T_OPEN1 = 5.8, 9.4       # la puerta se ensancha
T_G1, T_G2 = 7.2, 11.2
T_DROP, T_HAND, T_GO = 12.2, 13.1, 13.2
T_WHITE0, T_END = 16.0, 18.2


class Puerta(ForestShot):
    seed = 90
    moon = None
    sky = ((4, 5, 14), (22, 24, 44))
    far_col = (10, 13, 24)
    mid_col = (6, 8, 14)
    near_col = (2, 2, 4)
    fog_col = (96, 92, 100)
    ground = ((28, 30, 36), (8, 9, 12))
    flies = 5
    drift = 1.2
    DX = 735

    def __init__(self, tau0, dur, fade_in=0.4, fade_out=0.4):
        self.tau0, self.dur, self.fade_in, self.fade_out = tau0, dur, fade_in, fade_out
        super().__init__()

    def frame(self, t):
        return ForestShot.frame(self, t + self.tau0)

    # --- posiciones
    def ax(self, tau):
        return ramp(tau, [0, T_WALK0, T_WALK1, T_GO, T_END - 0.8, 99], [130, 130, 440, 440, 690, 690])

    def door_w(self, tau):
        return 40 + 150 * sm((tau - T_OPEN0) / (T_OPEN1 - T_OPEN0)) + 90 * sm((tau - 12.0) / 5.0)

    def door(self, f, tau):
        w = self.door_w(tau)
        k = min(1.7, 0.5 + 0.6 * w / 200.0)
        cx, base, h = self.DX, 486, 290
        fl = 0.95 + 0.05 * math.sin(tau * 9)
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
        tr = (3, 4, 7)
        L, R = cx - w / 2, cx + w / 2
        cv2.fillPoly(f, [np.array([(L - 72, base + 6), (L - 10, base + 6), (L + 4, base - h + 20), (L - 34, base - h - 36), (L - 58, base - h * 0.5)], np.int32)], tr, lineType=cv2.LINE_AA)
        cv2.fillPoly(f, [np.array([(R + 10, base + 6), (R + 76, base + 6), (R + 56, base - h * 0.5), (R + 40, base - h - 36), (R - 4, base - h + 20)], np.int32)], tr, lineType=cv2.LINE_AA)
        cv2.polylines(f, [np.array([(L - 34, base - h - 36), (cx - 20, base - h - 62), (R + 40, base - h - 36)], np.int32)], False, tr, 12, cv2.LINE_AA)
        for sx in (-1, 1):
            bx = L - 30 if sx < 0 else R + 30
            cv2.line(f, (int(bx), int(base - h * 0.62)), (int(bx + sx * 62), int(base - h * 0.8)), tr, 8, cv2.LINE_AA)

    def actors(self, f, tau):
        self.door(f, tau)
        # las sombras (borrosas) al fondo a la izquierda
        al = 1.0 * sm((tau + 0.5) / 3.0)
        listen = sm((tau - T_SHAD) / 1.6)
        for i, (sx, sc, sa, dr) in enumerate(((90, 1.05, 0.55, -1), (190, 0.92, 0.45, 1), (280, 0.82, 0.35, -1))):
            sway = 6 * math.sin(tau * 0.7 + i) * (1 - listen)
            soft_slender(f, sx + sway, 470, sc, min(1.0, al * sa * 2.6), 3.0, dr * 20 * listen * sc)
        ax = self.ax(tau)
        tx = ax + ramp(tau, [0, T_HAND - 0.6, T_HAND], [92, 92, 76])
        moving = (T_WALK0 < tau < T_WALK1) or (T_GO < tau < T_END - 0.8)
        sh = ramp(tau, [0, T_WALK1 - 0.1, T_BOX, T_DROP, T_DROP + 0.7, T_HAND, 99], [0.25, 0.25, 0.8, 0.8, 0.25, 1.35, 1.35])
        el = ramp(tau, [0, T_WALK1 - 0.1, T_BOX, T_DROP, T_DROP + 0.7, T_HAND, 99], [0.3, 0.3, 0.8, 0.8, 0.3, 0.05, 0.05])
        hand = F.person_side(f, ax, 490, 1.55, 1, F.ALEX, t=tau, walk=moving, arm_front=(sh, el), shadow=False)
        tb = ramp(tau, [0, T_HAND - 0.1, T_HAND + 0.3, 99], [-0.1, -0.1, -1.35, -1.35])
        th = F.person_side(f, tx, 490, 1.12, 1, F.TOMMY, t=tau + 0.3, walk=moving, arm_front=(0.15, 0.2), arm_back=(tb, 0.05),
                           head_tilt=0.6 if T_G1 - 0.5 < tau < T_G2 else 0.0, shadow=False, cap=True)
        # calidez en las caras
        E.glow(f, ax + 12, 340, 70, (255, 214, 160), 0.14 * sm((tau - 3) / 2.0))
        E.glow(f, tx + 8, 372, 60, (255, 214, 160), 0.14 * sm((tau - 3) / 2.0))
        # la caja: en la mano, cae junto a ellos y se queda sonando
        if tau >= T_BOX - 0.5:
            hx, hy = ax + 50, 358
            if tau < T_DROP:
                bx, by = hand[0] + 8, hand[1] - 14
                if tau < T_BOX:
                    bx, by = lerp(ax + 30, bx, sm((tau - (T_BOX - 0.5)) / 0.5)), lerp(398, by, sm((tau - (T_BOX - 0.5)) / 0.5))
            else:
                u = sm((tau - T_DROP) / 0.7)
                bx, by = lerp(ax + 50, ax + 40, u), lerp(358, 496, u * u)
            op = 1.0 if tau >= T_CUT else 0.0
            gl = 0.6 + 0.3 * math.sin(tau * 3) if tau >= T_CUT else 0.15
            draw_box(f, bx, by, 46, lid=op, key=tau * 3, glow=gl, t=tau)
            if tau > T_DROP + 0.7 and tau < T_END:
                bx2 = ax + 40 if tau < T_GO else self.ax(T_GO) + 40
                E.glow(f, bx2, 486, 70, (255, 214, 140), 0.35)

    def front(self, f, tau):
        fl = sm((tau - 8.0) / 8.0) * 0.22
        f += (np.array((255, 224, 168), np.float32) - f) * fl
        wh = sm((tau - T_WHITE0) / 2.0)
        f += (255.0 - f) * wh

    def cam(self, tau):
        k = sm(tau / T_END)
        return lerp(1.0, 1.14, k), lerp(0.5, 0.57, k), 0.55


# ======================================================================= 2. la caja
class Caja:
    grain = 0.03
    fade_in = 0.15
    fade_out = 0.2

    def __init__(self, dur):
        self.dur = dur
        self.pn = E.pines(W + 100, 420, 200, 330, 31, 70)[:, :W]
        self.notes = [dt + 0.9 for dt, _ in MELO if dt + 0.9 < dur]

    def frame(self, t):
        f = E.vgrad((32, 24, 30), (10, 8, 12))
        E.glow(f, 850, 230, 640, (255, 208, 146), 0.85)
        for (x, y, r, a) in ((700, 150, 70, 0.5), (910, 340, 100, 0.4), (770, 430, 60, 0.35), (990, 150, 50, 0.4), (610, 270, 40, 0.3)):
            E.glow(f, x, y, r, (255, 224, 170), a)
        E.paint(f, cv2.GaussianBlur(self.pn, (0, 0), 9) * 0.55, (8, 8, 12))
        cx, cy = 470 + 2 * math.sin(t * 9), 330
        w = 280
        lid = sm((t - 0.2) / 0.9)
        keyang = (t - 0.5) * 5.0 if t > 0.5 else 0.0
        hoodie = (38, 66, 48)
        for sg in (-1, 1):
            hx, hy = cx + sg * 98, 428
            cv2.line(f, (int(cx + sg * 380), 640), (int(hx + sg * 12), int(hy + 30)), hoodie, 84, cv2.LINE_AA)
            cv2.line(f, (int(cx + sg * 380), 640), (int(hx + sg * 12), int(hy + 30)), (66, 104, 76), 8, cv2.LINE_AA)
            cv2.ellipse(f, (int(hx), int(hy)), (50, 24), 0, 0, 360, SKIN_LIT, -1, cv2.LINE_AA)
        E.glow(f, cx, cy, 240, (255, 200, 120), 0.30)
        draw_box(f, cx, cy, w, lid=lid, key=keyang, glow=0.9 * lid, t=t)
        for sg in (-1, 1):   # dedos al frente
            for j in range(3):
                cv2.ellipse(f, (int(cx + sg * (92 + 14 * j)), int(cy + 0.20 * w + 6)), (13, 9), 0, 0, 360, shade(SKIN_LIT, 0.95), -1, cv2.LINE_AA)
        # notas luminosas que suben
        for i, tn in enumerate(self.notes):
            u = (t - tn) / 2.2
            if 0 < u < 1:
                x = cx + ((i * 53) % 120 - 60) * 1.6
                y = cy - 120 - 110 * u
                a = (1 - u) * min(1.0, u * 8)
                E.glow(f, x, y, 22, (255, 226, 150), 1.3 * a)
                for ang in (0, math.pi / 2):
                    dx, dy = math.cos(ang) * 9 * a, math.sin(ang) * 9 * a
                    cv2.line(f, (int(x - dx), int(y - dy)), (int(x + dx), int(y + dy)), (255, 244, 200), 1, cv2.LINE_AA)
        # luciernagas desenfocadas
        for i in range(7):
            x = 100 + i * 130 + 30 * math.sin(t * 0.6 + i)
            y = 150 + 40 * math.cos(t * 0.5 + i * 2) + (i % 3) * 120
            E.glow(f, x, y, 14, (220, 235, 130), 0.5 * max(0.0, math.sin(t * 1.3 + i * 2)) ** 2)
        return E.camera(f, zoom=lerp(1.0, 1.07, sm(t / self.dur)), cx=0.5, cy=0.56)


# ======================================================================= 4. amanecer
DAD = dict(F.ALEX, hoodie=(92, 100, 126), hoodie_hi=(130, 140, 168), hoodie_lo=(60, 66, 88), hair=(86, 78, 74), hair_hi=(130, 120, 110),
           pants=(46, 52, 72), bag=None)
G3_AT, G4_AT = 0.8, 9.7
DAD_GO, DAD_ARR = 4.4, 9.0


class Amanecer(ForestShot):
    seed = 120
    sky = ((46, 58, 100), (255, 196, 140))
    moon = (700, 372, 440)
    moon_col = (255, 196, 120)
    far_col = (104, 84, 98)
    mid_col = (52, 44, 62)
    near_col = (10, 9, 16)
    fog_col = (255, 204, 156)
    ground = ((126, 104, 100), (38, 32, 40))
    flies = 0
    use_edge = True
    ground_y = 440
    fade_in = 0.05
    fade_out = 0.8

    def setup(self):
        self.stars = []
        self.dur = G4_AT + D["g_4"] + 1.0

    def mid(self, f, t):
        # la casita al fondo, a la derecha
        hx, base = 880, 452
        cv2.fillPoly(f, [np.array([(hx - 84, base - 92), (hx + 84, base - 92), (hx + 70, base), (hx - 70, base)], np.int32)], (84, 66, 76), cv2.LINE_AA)
        cv2.fillPoly(f, [np.array([(hx - 104, base - 88), (hx, base - 152), (hx + 104, base - 88)], np.int32)], (52, 40, 54), cv2.LINE_AA)
        cv2.rectangle(f, (hx + 40, base - 150), (hx + 62, base - 104), (60, 46, 58), -1, cv2.LINE_AA)
        for i in range(5):    # humo
            E.glow(f, hx + 52 + 8 * math.sin(t * 0.8 + i), base - 160 - i * 18 - (t * 6) % 18, 18 + i * 3, (200, 190, 200), 0.22 - i * 0.03)
        cv2.rectangle(f, (hx - 56, base - 70), (hx - 20, base - 40), (255, 214, 140), -1, cv2.LINE_AA)
        E.glow(f, hx - 38, base - 55, 70, (255, 200, 120), 0.5)
        cv2.rectangle(f, (hx + 14, base - 68), (hx + 50, base), (50, 36, 40), -1, cv2.LINE_AA)
        door_open = sm((t - (DAD_GO - 0.4)) / 0.4)
        if door_open > 0:
            cv2.rectangle(f, (hx + 14, base - 68), (hx + 50, base), (255, 214, 150), -1, cv2.LINE_AA)
            E.glow(f, hx + 32, base - 30, 90, (255, 214, 150), 0.5 * door_open * (1 - sm((t - DAD_GO - 0.8) / 1.0)))

    def actors(self, f, t):
        hug = sm((t - DAD_ARR) / 0.8)
        walk_ax = ramp(t, [0, 0.4, DAD_ARR], [70, 70, 430])
        ax = lerp(walk_ax, 458, hug)
        tx = lerp(walk_ax + 72, 505, hug)
        walking = 0.4 < t < DAD_ARR
        # papa
        run_u = sm((t - DAD_GO) / (DAD_ARR - DAD_GO)) if False else min(1.0, max(0.0, (t - DAD_GO) / (DAD_ARR - DAD_GO)))
        dx = lerp(868, 548, run_u)
        dg = lerp(456, 488, run_u)
        ds = lerp(0.62, 1.42, run_u)
        # abrazo: brazos
        hugarm = sm((t - DAD_ARR) / 0.9)
        # Alex
        a_arm = (lerp(0.25, 1.75, hugarm), lerp(0.3, 0.1, hugarm)) if hugarm > 0 else (0.25, 0.3)
        F.person_side(f, ax, 488, 1.3, 1, F.ALEX, t=t, walk=walking, arm_front=a_arm, lean=0.4 * hug, shadow=False)
        if t >= DAD_GO:
            if t < DAD_ARR:
                F.person_side(f, dx, dg, ds, -1, DAD, t=t * 1.7, walk=True, arm_front=(0.9, 1.0), arm_back=(-0.7, 0.9), lean=1.0, shadow=False)
            else:
                F.person_side(f, dx, dg, ds, -1, DAD, t=t, walk=False, arm_front=(lerp(0.9, 1.95, hugarm), 0.1), arm_back=(lerp(-0.7, 1.7, hugarm), 0.0),
                              lean=1.0 + 0.8 * hugarm, shadow=False)
        t_arm = (lerp(0.12, 1.55, hugarm), 0.2)
        F.person_side(f, tx, 488, 0.95, 1, F.TOMMY, t=t + 0.3, walk=walking, arm_front=t_arm, arm_back=(lerp(-0.1, 1.2, hugarm), 0.2), cap=True, shadow=False)
        if hug > 0:
            E.glow(f, 500, 380, 200, (255, 214, 160), 0.30 * hug)

    def front(self, f, t):
        for off in np.linspace(-0.9, 0.9, 7):
            E.cone(f, 700, 372, -math.pi / 2 + off, 520, 0.05, (255, 214, 150), 0.12)
        wh = 1 - sm(t / 1.5)
        f += (255.0 - f) * wh

    def cam(self, t):
        k = sm(t / self.dur)
        return lerp(1.0, 1.12, k), lerp(0.5, 0.52, k), lerp(0.55, 0.6, k)


# ======================================================================= 5. cierre
class Cierre(ForestShot):
    seed = 140
    moon = None
    sky = ((10, 14, 34), (126, 96, 108))
    far_col = (30, 30, 52)
    mid_col = (16, 18, 32)
    near_col = (3, 4, 8)
    fog_col = (150, 140, 166)
    ground = ((40, 44, 58), (12, 13, 19))
    flies = 16
    fly_area = (120, 330, 760, 500)
    ground_y = 440
    fade_in = 0.9
    fade_out = 0.9
    drift = 2.0

    def setup(self):
        self.dur = 10.2
        self.stars = [(x, y, b * 0.6) for (x, y, b) in self.stars]

    def back(self, f, t):
        E.glow(f, 790, 330, 420, (255, 170, 120), 0.40)

    def mid(self, f, t):
        # el Esbelto, muy al fondo entre los pinos, quieto, escuchando
        al = 0.75 * sm((t - 3.4) / 2.2)
        soft_slender(f, 640, 436, 0.55, al, 3.2, 9 * sm((t - 5.0) / 3.0))
        # piedra y caja
        cx = 300
        cv2.ellipse(f, (cx, 474), (140, 40), 0, 0, 360, (28, 32, 44), -1, cv2.LINE_AA)
        cv2.ellipse(f, (cx, 462), (124, 33), 0, 0, 360, (66, 74, 94), -1, cv2.LINE_AA)
        cv2.ellipse(f, (cx - 14, 456), (86, 20), 0, 190, 350, (98, 106, 128), 3, cv2.LINE_AA)
        g = sum(math.exp(-(t - tn) / 0.9) for tn, _ in MELO_END if tn <= t)
        gl = 0.55 + 0.45 * min(1.0, g)
        E.glow(f, cx, 420, 230, (255, 200, 120), 0.25 * gl)
        draw_box(f, cx, 424, 150, lid=1.0, key=t * 0.9 * max(0.0, 1 - t / 12.0), glow=gl, t=t * 0.4)
        # polvo de luz que sube de la caja
        for i in range(8):
            u = ((t * 0.12 + i / 8.0) % 1.0)
            E.glow(f, cx - 40 + (i * 37) % 80 + 14 * math.sin(t + i), 400 - 150 * u, 10, (255, 226, 160), 0.7 * math.sin(math.pi * u))

    def front(self, f, t):
        E.glow(f, 300, 440, 320, (255, 200, 130), 0.07)

    def cam(self, t):
        k = sm(t / self.dur)
        return lerp(1.0, 1.32, k), lerp(0.5, 0.40, k), lerp(0.55, 0.72, k)


# ======================================================================= 6. titulo
class Titulo:
    grain = 0.02
    fade_in = 0.9
    fade_out = 0.9

    def __init__(self, dur):
        self.dur = dur

    def frame(self, t):
        f = np.zeros((H, W, 3), np.float32)
        fo = 1 - sm((t - (self.dur - 1.0)) / 0.9)
        a = sm((t - 0.5) / 1.2) * fo
        title = "SOMBRA DEL BOSQUE"
        shown = len(title) if t > 2.2 else int(max(0, t - 0.5) * 11)
        E.put_text(f, " ".join(title[:shown]), 232, 40, a, False, (226, 220, 206))
        E.put_text(f, "FINAL: LA CAJA DE MÚSICA", 322, 20, sm((t - 2.0) / 1.2) * fo * 0.8, False, (214, 176, 100))
        E.glow(f, 512, 300, 260, (255, 200, 120), 0.05 * a)
        return f


# ======================================================================= pelicula
P1 = Puerta(0.0, T_CUT, 0.5, 0.12)
CJ = Caja(3.8)
P2 = Puerta(T_CUT, T_END - T_CUT, 0.12, 0.001)
AM = Amanecer()
CI = Cierre()
TT = Titulo(4.4)
SHOTS = [P1, CJ, P2, AM, CI, TT]


def _starts():
    out, s = [], 0.0
    for sh in SHOTS:
        out.append(s)
        s += sh.dur
    return out


_ST = _starts()


def _tau(g):      # segundo local en la toma 3 para un tau
    return _ST[2] + (g - T_CUT)


SUBS = [
    (_tau(T_G1), _tau(T_G1) + D["g_1"], "Esa canción...\nmamá la tarareaba."),
    (_tau(T_G2), _tau(T_G2) + D["g_2"], "La puerta se abre una sola vez...\npero nadie dijo que fuera solo para uno."),
    (_ST[3] + G3_AT, _ST[3] + G3_AT + D["g_3"], "Cruzamos juntos. Y el bosque,\npor primera vez, nos dejó ir."),
    (_ST[3] + G4_AT, _ST[3] + G4_AT + D["g_4"], "¡Alex! ¡Tommy! ... \nMis niños... mis niños."),
    (_ST[4] + 3.1, _ST[4] + 3.1 + D["g_5"], "Dejé la caja de música junto a la puerta.\nA veces, de noche, todavía se oye."),
]
STILLS = [(0, 1.5), (0, 4.8), (1, 2.0), (1, 3.2), (2, 1.0), (2, 3.0), (2, 4.5), (2, 7.8), (2, 10.0), (2, 11.8),
          (3, 3.0), (3, 7.5), (3, 9.5), (3, 14.0), (4, 2.0), (4, 6.0), (4, 9.0), (5, 3.5)]


# ======================================================================= audio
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


def melody(mix, notes, t0, gain, low_every=3):
    for i, (dt, f) in enumerate(notes):
        menu_music.bell(mix, t0 + dt, f * 2, gain, 3.4, pan=-0.3 if i % 2 else 0.3)
        if i % low_every == 0:
            menu_music.bell(mix, t0 + dt + 0.02, f, gain * 0.9, 3.4)


def audio(mix, starts):
    s0, s1, s2, s3, s4, s5 = starts
    # --- bases
    mix.ambience(0.13)
    mix.wind(0.09)
    mix.crickets(s0, s2 + 9, 0.02)
    mix.crickets(s4, s5, 0.02)
    mix.pad([(0, 0), (s0 + 1.5, 0.05), (s2 + 0.6, 0.09), (s2 + 4.0, 0.05), (s2 + 8.0, 0)],
            freqs=(55.0, 110.0, 164.81, 220.0, 329.63), gains=(1.0, 0.7, 0.45, 0.3, 0.2))
    mix.pad([(s2 + 3.0, 0), (s2 + 9.0, 0.10), (s3 + 2.0, 0.09), (s3 + 12.0, 0.10), (s4 + 1.0, 0.06), (s4 + 8.0, 0.05), (s5 + 1.0, 0.0)],
            freqs=(65.41, 130.81, 196.0, 261.63, 329.63), gains=(1.0, 0.7, 0.5, 0.35, 0.25))
    # --- 1. llegada
    mix.heart(s0 + 0.3, s0 + 5.0, 0.03, 0.06, 56, 66)
    mix.steps([s0 + 0.4 + k * 0.5 for k in range(7)], 0.1, 0.2, -0.8, -0.2)
    mix.steps([s0 + 0.66 + k * 0.5 for k in range(7)], 0.06, 0.12, -0.6, 0.0)
    # --- 2. la caja
    mix.creak(s1 + 0.2, 0.05, 0.6, 300, 420)
    for k in range(18):
        n = int(0.02 * mixlib.SR)
        mix.place(mix.fx, mixlib.band_noise(n, 2000, 7000) * np.exp(-np.arange(n) / 90.0), s1 + 0.6 + k * 0.12, 0.10, 0.2)
    melody(mix, MELO, s1 + 0.9, 0.06)
    # --- 3. la puerta se ensancha
    def g(tau):
        return s2 + (tau - T_CUT)
    mix.riser(g(T_OPEN0), g(T_OPEN1), 0.16, 300, 1100)
    mix.voice("g_1", g(T_G1), 1.0, pan=0.2)
    mix.voice("g_2", g(T_G2), 1.0, pan=-0.1)
    mix.hit(g(T_DROP + 0.7), 0.10, 120)
    mix.steps([g(T_GO) + k * 0.5 for k in range(7)], 0.08, 0.1, 0.0, 0.5)
    mix.steps([g(T_GO) + 0.25 + k * 0.5 for k in range(7)], 0.05, 0.06, 0.1, 0.6)
    mix.riser(g(T_WHITE0 - 0.3), g(T_END), 0.14, 500, 1500)
    mix.gust(g(T_WHITE0 - 1.0), 3.0, 0.18)
    # --- 4. amanecer
    birds(mix, s3 + 0.3, s3 + 14, 0.05)
    mix.voice("g_3", s3 + G3_AT, 1.0, pan=0.0)
    mix.steps([s3 + 1.0 + k * 0.52 for k in range(15)], 0.05, 0.05, -0.5, 0.3)
    mix.steps([s3 + 1.26 + k * 0.52 for k in range(14)], 0.03, 0.03, -0.4, 0.3)
    mix.steps([s3 + DAD_GO + 0.2 + k * 0.30 for k in range(16)], 0.03, 0.2, 0.7, 0.1)
    mix.voice("g_4", s3 + G4_AT, 1.0, pan=0.1)
    for i, n in enumerate((523.25, 659.25, 783.99)):
        menu_music.bell(mix, s3 + G4_AT + 0.5 + i * 0.9, n, 0.03, 3.4)
    # --- 5. cierre
    mix.silence(s4 + 2.6, s4 + 3.3, 0.18)
    melody(mix, MELO_END, s4, 0.06)
    mix.voice("g_5", s4 + 3.1, 1.0)
    mix.sub(s4 + 4.0, s4 + 8.5, 38, 0.05)
    mix.whisper(1, s4 + 7.0, 0.09, 0.6)
    # --- 6. titulo
    menu_music.bell(mix, s5 + 0.9, 220.0, 0.05, 4.0)
    menu_music.bell(mix, s5 + 1.0, 329.63, 0.035, 4.0)
