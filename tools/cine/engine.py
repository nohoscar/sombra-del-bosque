"""Motor de cinematicas de Sombra del Bosque (propio, independiente de otros proyectos).

Dibuja cada cuadro con numpy + OpenCV (formas suavizadas), con capas de paralaje,
niebla que corre, luciernagas, luz con brillo, grano de pelicula y barras de cine.
Escribe un MP4 con ffmpeg. Sin servicios de pago.
"""
import math
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1024, 576, 24
FONT_SERIF = "C:/Windows/Fonts/georgia.ttf"
FONT_SERIF_I = "C:/Windows/Fonts/georgiai.ttf"


def rng(seed):
    return np.random.default_rng(seed)


def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- fondos
def vgrad(top, bot, w=W, h=H):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.array(top, np.float32)
    bot = np.array(bot, np.float32)
    return np.repeat(top + (bot - top) * t, w, axis=1)


def noise(w, h, seed, scales=(3, 6, 12, 24)):
    """Ruido suave que se repite en horizontal (para que la niebla corra sin cortes)."""
    r = rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for s in scales:
        rows = max(2, int(s * h / w) + 1)
        small = r.random((rows, s)).astype(np.float32)
        big = cv2.resize(np.tile(small, (1, 3)), (3 * w, h), interpolation=cv2.INTER_CUBIC)
        out += big[:, w:2 * w] * amp
        tot += amp
        amp *= 0.5
    out /= tot
    out = (out - out.min()) / (out.max() - out.min() + 1e-6)
    return out


def pines(width, base_y, hmin, hmax, seed, spacing, h=H):
    """Mascara (0..1) de una hilera de pinos. Ancha, para poder mover la camara."""
    r = rng(seed)
    m = np.zeros((h, width), np.uint8)
    x = -30.0
    while x < width + 30:
        ph = r.uniform(hmin, hmax)
        pw = ph * r.uniform(0.20, 0.30)
        tiers = 6
        top = base_y - ph
        right = [(x, top)]
        for i in range(tiers):
            y = top + ph * 0.92 * (i + 1) / tiers
            hw = pw * (i + 1) / tiers
            right.append((x + hw, y))
            right.append((x + hw * 0.5, y - ph * 0.02))
        right.append((x + pw * 0.08, base_y))
        left = [(2 * x - px, py) for (px, py) in reversed(right)]
        pts = np.array(right + left, np.int32)
        cv2.fillPoly(m, [pts], 255, lineType=cv2.LINE_AA)
        x += spacing * r.uniform(0.6, 1.4)
    return m.astype(np.float32) / 255.0


def paint(frame, mask, color, alpha=1.0):
    a = (mask * alpha)[..., None]
    frame[:] = frame * (1 - a) + np.array(color, np.float32) * a


# ---------------------------------------------------------------- luz
_glow_cache = {}


def glow(frame, x, y, radius, color, intensity=1.0):
    key = int(radius)
    if key not in _glow_cache:
        s = key * 2 + 1
        yy, xx = np.mgrid[-key:key + 1, -key:key + 1].astype(np.float32)
        d = np.sqrt(xx * xx + yy * yy) / key
        _glow_cache[key] = np.clip(1 - d, 0, 1) ** 2.2
    g = _glow_cache[key]
    s = g.shape[0]
    x0, y0 = int(x) - key, int(y) - key
    fx0, fy0 = max(0, x0), max(0, y0)
    fx1, fy1 = min(frame.shape[1], x0 + s), min(frame.shape[0], y0 + s)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    sub = g[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0][..., None]
    frame[fy0:fy1, fx0:fx1] += sub * np.array(color, np.float32) * intensity


def cone(frame, x, y, angle, length, spread, color, intensity=1.0):
    """Cono de linterna (suave) sumado a la imagen."""
    m = np.zeros(frame.shape[:2], np.uint8)
    a1, a2 = angle - spread, angle + spread
    pts = np.array([(x, y), (x + math.cos(a1) * length, y + math.sin(a1) * length),
                    (x + math.cos(a2) * length, y + math.sin(a2) * length)], np.int32)
    cv2.fillPoly(m, [pts], 255, lineType=cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 14).astype(np.float32) / 255.0
    yy, xx = np.mgrid[0:frame.shape[0], 0:frame.shape[1]].astype(np.float32)
    fall = np.clip(1 - np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / length, 0, 1)
    frame += (m * fall)[..., None] * np.array(color, np.float32) * intensity


class Fireflies:
    def __init__(self, n, seed, area=(0, 0, W, H)):
        r = rng(seed)
        x0, y0, x1, y1 = area
        self.p = [(r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(0, 6.28), r.uniform(0.4, 1.0)) for _ in range(n)]

    def draw(self, frame, t):
        for (x, y, ph, sp) in self.p:
            px = x + math.sin(t * sp + ph) * 26
            py = y + math.cos(t * sp * 0.7 + ph * 2) * 14
            b = max(0.0, math.sin(t * 1.3 * sp + ph * 3)) ** 3
            glow(frame, px, py, 9, (210, 235, 120), 0.9 * b)


# ---------------------------------------------------------------- figuras
def alex_back(frame, x, ground, scale, t, walk=True, light=True, face=1):
    """Alex visto de espaldas: sudadera verde, cuerpo redondeado, linterna en la mano."""
    s = scale
    ph = t * 7.0 if walk else 0.0
    sw = math.sin(ph) if walk else 0.0
    bob = abs(math.cos(ph)) * 3 * s if walk else 0.0
    dark = (14, 18, 16)
    hood = (38, 66, 48)
    hood_hi = (66, 104, 76)
    jeans = (28, 34, 52)
    hip_y = ground - 46 * s - bob
    f = face
    # piernas
    for side, sg in ((-1, -1), (1, 1)):
        fx = x + sg * 7 * s + sw * sg * 9 * s * f
        cv2.line(frame, (int(x + sg * 5 * s), int(hip_y)), (int(fx), int(ground)), jeans, max(2, int(9 * s)), cv2.LINE_AA)
        cv2.ellipse(frame, (int(fx), int(ground)), (int(6 * s), int(3 * s)), 0, 0, 360, dark, -1, cv2.LINE_AA)
    # sombra en el suelo
    sh = np.zeros(frame.shape[:2], np.float32)
    cv2.ellipse(sh, (int(x), int(ground)), (int(26 * s), int(6 * s)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    sh = cv2.GaussianBlur(sh, (0, 0), 5 * s)
    frame *= (1 - sh * 0.55)[..., None]
    # torso redondeado: sudadera con cintura suelta y hombros caidos
    sh_y = hip_y - 34 * s
    cv2.ellipse(frame, (int(x), int(sh_y + 16 * s)), (int(17 * s), int(22 * s)), 0, 0, 360, hood, -1, cv2.LINE_AA)
    cv2.ellipse(frame, (int(x), int(hip_y - 2 * s)), (int(15 * s), int(9 * s)), 0, 0, 360, hood, -1, cv2.LINE_AA)
    cv2.ellipse(frame, (int(x - 6 * s), int(sh_y + 18 * s)), (int(7 * s), int(18 * s)), 0, 0, 360, (30, 56, 40), -1, cv2.LINE_AA)
    cv2.ellipse(frame, (int(x + 8 * s), int(sh_y + 14 * s)), (int(5 * s), int(16 * s)), 0, 0, 360, hood_hi, -1, cv2.LINE_AA)
    cv2.line(frame, (int(x), int(sh_y + 4 * s)), (int(x), int(hip_y - 6 * s)), (28, 50, 36), max(1, int(2 * s)), cv2.LINE_AA)
    # brazos
    arm_l = (x - 21 * s, sh_y + 20 * s + sw * 3 * s)
    cv2.line(frame, (int(x - 17 * s), int(sh_y + 4 * s)), (int(arm_l[0]), int(arm_l[1])), hood, max(2, int(8 * s)), cv2.LINE_AA)
    hand = (x + 24 * s * f, sh_y + 12 * s)
    cv2.line(frame, (int(x + 17 * s), int(sh_y + 4 * s)), (int(hand[0]), int(hand[1])), hood, max(2, int(8 * s)), cv2.LINE_AA)
    # capucha y cabeza
    hy = sh_y - 13 * s
    cv2.circle(frame, (int(x), int(hy)), int(13 * s), hood, -1, cv2.LINE_AA)
    cv2.ellipse(frame, (int(x), int(hy + 7 * s)), (int(10 * s), int(5 * s)), 0, 0, 180, hood_hi, -1, cv2.LINE_AA)
    cv2.circle(frame, (int(x - 4 * s), int(hy - 4 * s)), int(5 * s), hood_hi, -1, cv2.LINE_AA)
    return hand


def slender(frame, x, ground, scale, alpha=1.0):
    """El Esbelto: muy alto, delgado, sin cara. Se mezcla con lo que hay detras."""
    s = scale
    col = np.array((120, 124, 140), np.float32)
    layer = np.zeros(frame.shape[:2], np.uint8)
    top = ground - 230 * s
    # cuerpo largo y flaco, cuello fino, cabeza pequena sin cara, brazos hasta las rodillas
    body = np.array([(x - 5 * s, top + 34 * s), (x + 5 * s, top + 34 * s), (x + 8 * s, ground - 100 * s),
                     (x + 4 * s, ground), (x - 4 * s, ground), (x - 8 * s, ground - 100 * s)], np.int32)
    cv2.fillPoly(layer, [body], 255, cv2.LINE_AA)
    cv2.ellipse(layer, (int(x), int(top + 18 * s)), (int(6 * s), int(15 * s)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    cv2.line(layer, (int(x - 6 * s), int(top + 44 * s)), (int(x - 20 * s), int(ground - 60 * s)), 255, max(1, int(3 * s)), cv2.LINE_AA)
    cv2.line(layer, (int(x + 6 * s), int(top + 44 * s)), (int(x + 20 * s), int(ground - 60 * s)), 255, max(1, int(3 * s)), cv2.LINE_AA)
    layer = cv2.GaussianBlur(layer, (0, 0), 1.6)
    # se apaga hacia los pies, como si la niebla se lo tragara
    yy = np.arange(frame.shape[0], dtype=np.float32)[:, None]
    fadeY = np.clip((ground - yy) / (80 * s) + 0.25, 0, 1)
    a = (layer.astype(np.float32) / 255.0 * alpha * fadeY)[..., None]
    frame[:] = frame * (1 - a) + col * a


# ---------------------------------------------------------------- texto
_font_cache = {}


def text_layer(text, size, italic=False, width=W):
    key = (text, size, italic, width)
    if key in _font_cache:
        return _font_cache[key]
    font = ImageFont.truetype(FONT_SERIF_I if italic else FONT_SERIF, size)
    lines = text.split("\n")
    img = Image.new("L", (width, int(len(lines) * size * 1.5) + 12), 0)
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        w = d.textlength(ln, font=font)
        d.text(((width - w) / 2, 4 + i * size * 1.5), ln, fill=255, font=font)
    arr = np.asarray(img, np.float32) / 255.0
    _font_cache[key] = arr
    return arr


def put_text(frame, text, y, size=26, alpha=1.0, italic=True, color=(232, 228, 214)):
    """Escribe texto centrado. Funciona a cualquier resolucion: y y size se dan en la base de 1024x576."""
    if alpha <= 0:
        return
    s = frame.shape[1] / W
    m = text_layer(text, int(round(size * s)), italic, frame.shape[1])
    h = m.shape[0]
    y0 = int(y * s)
    y1 = min(frame.shape[0], y0 + h)
    if y1 <= y0:
        return
    a = (m[:y1 - y0] * alpha)[..., None]
    # sombra suave para que se lea sobre cualquier cosa
    sh = cv2.GaussianBlur(m[:y1 - y0], (0, 0), 3 * s)[..., None] * alpha * 0.8
    frame[y0:y1] = frame[y0:y1] * (1 - sh)
    frame[y0:y1] = frame[y0:y1] * (1 - a) + np.array(color, np.float32) * a


def upscale(img_u8, s):
    """Sube la imagen a otra resolucion (lanczos). El grano y la vineta ya vienen incluidos."""
    if abs(s - 1.0) < 1e-6:
        return img_u8
    return cv2.resize(img_u8, (int(round(W * s)), int(round(H * s))), interpolation=cv2.INTER_LANCZOS4)


# ---------------------------------------------------------------- acabado
_vig = None
_rg = rng(99)


def finish(frame, t, bars=True, grain=0.03, bloom=0.30, fade=1.0):
    global _vig
    # brillo suave en las luces
    if bloom > 0:
        br = np.clip(frame - 150, 0, None)
        frame += cv2.GaussianBlur(br, (0, 0), 14) * bloom * 2.2
    # vineta
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.68)) ** 2)
        _vig = np.clip(1.15 - d ** 2.1 * 0.62, 0.18, 1.0)[..., None]
    frame *= _vig
    # grano de pelicula
    if grain > 0:
        g = _rg.standard_normal((H, W, 1)).astype(np.float32) * 255 * grain
        frame += g
    frame *= fade
    if bars:
        frame[:58] = 0
        frame[H - 58:] = 0
    return np.clip(frame, 0, 255).astype(np.uint8)


def camera(frame, zoom=1.0, cx=0.5, cy=0.5):
    """Acercamiento suave (recorta y escala)."""
    if zoom <= 1.0005:
        return frame
    cw, ch = W / zoom, H / zoom
    x0 = clamp01(cx - cw / 2 / W) * W if False else min(max(cx * W - cw / 2, 0), W - cw)
    y0 = min(max(cy * H - ch / 2, 0), H - ch)
    M = np.array([[zoom, 0, -x0 * zoom], [0, zoom, -y0 * zoom]], np.float32)
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


# ---------------------------------------------------------------- video
class Video:
    def __init__(self, path, audio=None, crf=18, scale=1.0):
        w, h = int(round(W * scale)), int(round(H * scale))
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-"]
        if audio:
            cmd += ["-i", audio]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p"]
        if audio:
            cmd += ["-c:a", "aac", "-b:a", "160k", "-shortest"]
        cmd += [path]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, frame_u8):
        self.p.stdin.write(frame_u8.tobytes())

    def close(self):
        self.p.stdin.close()
        self.p.wait()

