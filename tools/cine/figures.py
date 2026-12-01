"""Personajes del motor de cinematicas: Alex (17) y Tommy (9), de espaldas y de perfil.

Todo se dibuja con formas redondeadas y suavizadas. Las medidas estan en pixeles de la base 1024x576
y se multiplican por `s` (escala). Los colores son RGB.
"""
import math
import numpy as np
import cv2

SKIN = (122, 96, 80)
JEANS = (30, 38, 60)
SHOE = (96, 92, 90)

ALEX = dict(hoodie=(38, 66, 48), hoodie_hi=(66, 104, 76), hoodie_lo=(26, 46, 34), hair=(30, 22, 20), hair_hi=(70, 56, 48),
            pants=JEANS, bag=(40, 44, 58))
TOMMY = dict(hoodie=(150, 52, 44), hoodie_hi=(190, 86, 70), hoodie_lo=(100, 34, 30), hair=(52, 36, 26), hair_hi=(94, 70, 52),
             pants=(46, 52, 74), bag=None, cap=(170, 60, 40))


def _i(v):
    return int(round(v))


def _line(f, a, b, col, th):
    cv2.line(f, (_i(a[0]), _i(a[1])), (_i(b[0]), _i(b[1])), col, max(1, _i(th)), cv2.LINE_AA)


def _ell(f, c, ax, col, ang=0, fill=-1, th=1):
    cv2.ellipse(f, (_i(c[0]), _i(c[1])), (max(1, _i(ax[0])), max(1, _i(ax[1]))), ang, 0, 360, col, fill, cv2.LINE_AA)


def _shade(col, k):
    return tuple(max(0, min(255, int(c * k))) for c in col)


def ground_shadow(f, x, ground, s, w=26):
    sh = np.zeros(f.shape[:2], np.float32)
    cv2.ellipse(sh, (_i(x), _i(ground)), (_i(w * s), max(2, _i(6 * s))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    sh = cv2.GaussianBlur(sh, (0, 0), 5 * s)
    f *= (1 - sh * 0.55)[..., None]


def limb(f, p0, l1, a1, l2, a2, th, col, face=1):
    """Brazo o pierna de dos segmentos. Los angulos salen de 'hacia abajo'; positivo = hacia donde mira."""
    e = (p0[0] + math.sin(a1) * l1 * face, p0[1] + math.cos(a1) * l1)
    h = (e[0] + math.sin(a1 + a2) * l2 * face, e[1] + math.cos(a1 + a2) * l2)
    _line(f, p0, e, col, th)
    _line(f, e, h, col, th * 0.88)
    cv2.circle(f, (_i(e[0]), _i(e[1])), max(1, _i(th * 0.46)), col, -1, cv2.LINE_AA)
    return e, h


# ------------------------------------------------------------------ de espaldas
def alex_back(f, x, ground, s, t, walk=True, face=1, pal=ALEX, shadow=True):
    """Alex de espaldas: cabello, capucha caida, mochila, tenis. Devuelve la mano de la linterna."""
    ph = t * 7.0 if walk else 0.0
    sw = math.sin(ph) if walk else 0.0
    bob = abs(math.cos(ph)) * 2.4 * s if walk else 0.0
    hip = ground - 49 * s - bob
    if shadow:
        ground_shadow(f, x, ground, s)
    # piernas (la de atras mas oscura)
    for sgn in (-1, 1):
        ph_l = sw * sgn
        lift = max(0.0, -ph_l) * 5 * s if walk else 0
        col = pal["pants"] if sgn == 1 else _shade(pal["pants"], 0.78)
        hp = (x + sgn * 5.5 * s, hip)
        foot = (x + sgn * 6 * s + ph_l * 12 * s * face, ground - lift)
        knee = ((hp[0] + foot[0]) / 2 + ph_l * 3 * s * face, (hp[1] + foot[1]) / 2 - 2 * s)
        _line(f, hp, knee, col, 11 * s)
        _line(f, knee, foot, col, 9 * s)
        _ell(f, (foot[0] + 3 * s * face, foot[1] - 1 * s), (8 * s, 3.6 * s), SHOE, 0)
        _ell(f, (foot[0] + 3 * s * face, foot[1] + 1.5 * s), (8 * s, 1.6 * s), (190, 186, 178), 0)
    sh_y = hip - 36 * s
    # brazo de atras
    _line(f, (x - 17 * s, sh_y + 5 * s), (x - 21 * s, sh_y + 19 * s + sw * 2 * s), _shade(pal["hoodie"], 0.8), 8 * s)
    _line(f, (x - 21 * s, sh_y + 19 * s + sw * 2 * s), (x - 20 * s, sh_y + 32 * s + sw * 3 * s), _shade(pal["hoodie"], 0.8), 7 * s)
    _ell(f, (x - 20 * s, sh_y + 34 * s + sw * 3 * s), (3.6 * s, 3.6 * s), _shade(SKIN, 0.6))
    # torso: hombros redondos y cintura
    body = np.array([(x - 14 * s, hip + 3 * s), (x - 19 * s, sh_y + 8 * s), (x - 16 * s, sh_y - 1 * s),
                     (x + 16 * s, sh_y - 1 * s), (x + 19 * s, sh_y + 8 * s), (x + 14 * s, hip + 3 * s)], np.int32)
    cv2.fillPoly(f, [body], pal["hoodie"], lineType=cv2.LINE_AA)
    for sg in (-1, 1):
        cv2.circle(f, (_i(x + sg * 15.5 * s), _i(sh_y + 4.5 * s)), _i(6 * s), pal["hoodie"], -1, cv2.LINE_AA)
    cv2.rectangle(f, (_i(x - 14.5 * s), _i(hip - 2 * s)), (_i(x + 14.5 * s), _i(hip + 4 * s)), pal["hoodie_lo"], -1, cv2.LINE_AA)
    # mochila
    if pal.get("bag"):
        bx0, by0, bx1, by1 = x - 12 * s, sh_y + 2 * s, x + 12 * s, sh_y + 31 * s
        cv2.rectangle(f, (_i(bx0), _i(by0)), (_i(bx1), _i(by1)), pal["bag"], -1, cv2.LINE_AA)
        _ell(f, (x, by0 + 2 * s), (12 * s, 5 * s), pal["bag"])
        _ell(f, (x, by1 - 1 * s), (12 * s, 4 * s), _shade(pal["bag"], 0.8))
        cv2.rectangle(f, (_i(x - 8 * s), _i(by0 + 15 * s)), (_i(x + 8 * s), _i(by0 + 24 * s)), _shade(pal["bag"], 1.25), -1, cv2.LINE_AA)
        _line(f, (x - 13 * s, sh_y + 2 * s), (x - 13 * s, sh_y + 22 * s), _shade(pal["bag"], 0.7), 2.4 * s)
        _line(f, (x + 13 * s, sh_y + 2 * s), (x + 13 * s, sh_y + 22 * s), _shade(pal["bag"], 0.7), 2.4 * s)
    else:
        _line(f, (x, sh_y + 3 * s), (x, hip - 3 * s), pal["hoodie_lo"], 1.6 * s)
    # luz de luna en el hombro lejano
    _line(f, (x + 17 * s * face, sh_y + 1 * s), (x + 19 * s * face, sh_y + 10 * s), pal["hoodie_hi"], 2.2 * s)
    # brazo de la linterna, doblado hacia delante
    sh_arm = (x + 17 * s * face, sh_y + 5 * s)
    elbow = (x + 26 * s * face, sh_y + 18 * s)
    hand = (x + 36 * s * face, sh_y + 14 * s)
    _line(f, sh_arm, elbow, pal["hoodie"], 8.5 * s)
    _line(f, elbow, hand, pal["hoodie"], 7.5 * s)
    _line(f, sh_arm, elbow, pal["hoodie_hi"], 1.8 * s)
    cv2.circle(f, (_i(hand[0]), _i(hand[1])), _i(3.8 * s), SKIN, -1, cv2.LINE_AA)
    # capucha caida (un bulto alrededor del cuello), cuello y cabeza
    _ell(f, (x, sh_y - 1 * s), (15 * s, 6.5 * s), pal["hoodie_lo"])
    _ell(f, (x, sh_y - 2.5 * s), (13 * s, 5 * s), pal["hoodie"])
    _line(f, (x, sh_y - 9 * s), (x, sh_y - 1 * s), _shade(SKIN, 0.55), 6 * s)
    hy = sh_y - 19 * s
    _ell(f, (x + 10.5 * s * face, hy + 2 * s), (2.6 * s, 3.6 * s), _shade(SKIN, 0.6))
    _ell(f, (x, hy), (11.2 * s, 12.2 * s), pal["hair"])
    cv2.ellipse(f, (_i(x), _i(hy)), (_i(10 * s), _i(11 * s)), 0, 200, 300, pal["hair_hi"], max(1, _i(2.2 * s)), cv2.LINE_AA)
    cv2.ellipse(f, (_i(x), _i(hy + 3 * s)), (_i(10 * s), _i(8 * s)), 0, 20, 160, _shade(pal["hair"], 0.6), max(1, _i(2 * s)), cv2.LINE_AA)
    return hand


# ------------------------------------------------------------------ de perfil
def person_side(f, x, ground, s, facing=1, pal=ALEX, t=0.0, walk=False, arm_front=(0.2, 0.3), arm_back=(-0.1, 0.1),
                lean=0.0, head_tilt=0.0, shadow=True, cap=False):
    """Persona de perfil mirando a `facing` (+1 derecha, -1 izquierda). Los brazos se dan como (hombro, codo) en radianes."""
    fc = facing
    ph = t * 6.5 if walk else 0.0
    sw = math.sin(ph) if walk else 0.0
    bob = abs(math.cos(ph)) * 2.0 * s if walk else 0.0
    hip = (x - lean * 3 * s * fc, ground - 49 * s - bob)
    if shadow:
        ground_shadow(f, x, ground, s, 22)
    # piernas
    for k, shade in ((-1, 0.78), (1, 1.0)):
        a = (sw * 0.5 * k) if walk else (0.08 * k)
        limb(f, (hip[0], hip[1]), 25 * s, a, 24 * s, -abs(a) * 0.6 - 0.05, 10.5 * s, _shade(pal["pants"], shade), fc)
        foot_x = hip[0] + (math.sin(a) * 25 + math.sin(a - abs(a) * 0.6 - 0.05) * 24) * s * fc
        _ell(f, (foot_x + 4 * s * fc, ground - 1.5 * s), (8.5 * s, 3.6 * s), SHOE)
    sh = (hip[0] + lean * 6 * s * fc, hip[1] - 36 * s)
    # brazo de atras
    limb(f, (sh[0] - 1 * s * fc, sh[1] + 5 * s), 15 * s, arm_back[0], 14 * s, arm_back[1], 7.5 * s, _shade(pal["hoodie"], 0.78), fc)
    # torso
    body = np.array([(hip[0] - 12 * s, hip[1] + 3 * s), (sh[0] - 12 * s, sh[1] + 4 * s), (sh[0] - 6 * s, sh[1] - 2 * s),
                     (sh[0] + 6 * s, sh[1] - 2 * s), (sh[0] + 12 * s, sh[1] + 4 * s), (hip[0] + 12 * s, hip[1] + 3 * s)], np.int32)
    cv2.fillPoly(f, [body], pal["hoodie"], lineType=cv2.LINE_AA)
    cv2.circle(f, (_i(sh[0]), _i(sh[1] + 4 * s)), _i(8 * s), pal["hoodie"], -1, cv2.LINE_AA)
    cv2.rectangle(f, (_i(hip[0] - 12.5 * s), _i(hip[1] - 2 * s)), (_i(hip[0] + 12.5 * s), _i(hip[1] + 4 * s)), pal["hoodie_lo"], -1, cv2.LINE_AA)
    _line(f, (sh[0] + 9 * s * fc, sh[1] + 5 * s), (hip[0] + 11 * s * fc, hip[1]), pal["hoodie_hi"], 2 * s)
    if pal.get("bag"):
        _ell(f, (sh[0] - 11 * s * fc, sh[1] + 18 * s), (7 * s, 14 * s), pal["bag"])
    # cuello y cabeza de perfil
    _line(f, (sh[0], sh[1] - 1 * s), (sh[0] + 1 * s * fc, sh[1] - 9 * s), _shade(SKIN, 0.7), 6 * s)
    _ell(f, (sh[0], sh[1] - 1 * s), (10 * s, 4.5 * s), pal["hoodie_lo"])
    hc = (sh[0] + (2 + head_tilt * 3) * s * fc, sh[1] - 20 * s)
    _ell(f, hc, (10.6 * s, 11.6 * s), _shade(SKIN, 0.78))
    nose = np.array([(hc[0] + 9.5 * s * fc, hc[1] - 1.5 * s), (hc[0] + 13.5 * s * fc, hc[1] + 2.5 * s), (hc[0] + 9 * s * fc, hc[1] + 4 * s)], np.int32)
    cv2.fillPoly(f, [nose], _shade(SKIN, 0.78), lineType=cv2.LINE_AA)
    # cabello atras y arriba
    _ell(f, (hc[0] - 2.6 * s * fc, hc[1] - 3 * s), (9.2 * s, 9.6 * s), pal["hair"])
    _ell(f, (hc[0] - 5.5 * s * fc, hc[1] + 1 * s), (5.5 * s, 8 * s), pal["hair"])
    if cap and pal.get("cap"):
        cv2.ellipse(f, (_i(hc[0] - 0.5 * s * fc), _i(hc[1] - 4.5 * s)), (_i(10.8 * s), _i(8 * s)), 0, 180, 360, pal["cap"], -1, cv2.LINE_AA)
        _line(f, (hc[0] + 4 * s * fc, hc[1] - 5 * s), (hc[0] + 15 * s * fc, hc[1] - 3 * s), pal["cap"], 3.5 * s)
    # ojo (un punto) y oreja
    cv2.circle(f, (_i(hc[0] + 5 * s * fc), _i(hc[1] - 0.5 * s)), max(1, _i(1.1 * s)), (14, 12, 12), -1, cv2.LINE_AA)
    _ell(f, (hc[0] - 3 * s * fc, hc[1] + 2 * s), (2.6 * s, 3.6 * s), _shade(SKIN, 0.62))
    # brazo del frente
    e, h = limb(f, (sh[0] + 1 * s * fc, sh[1] + 5 * s), 15 * s, arm_front[0], 14 * s, arm_front[1], 8 * s, pal["hoodie"], fc)
    cv2.circle(f, (_i(h[0]), _i(h[1])), _i(3.6 * s), SKIN, -1, cv2.LINE_AA)
    return h

