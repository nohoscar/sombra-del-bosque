"""Iconos del juego instalable (PWA). Uso: python tools/hacer_iconos.py -> public/icons/*.png"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "public", "icons")
os.makedirs(OUT, exist_ok=True)
S = 1024


def make(size, maskable=False):
    img = Image.new("RGB", (S, S))
    px = np.zeros((S, S, 3), np.float32)
    top, bot = np.array((10, 14, 30)), np.array((2, 3, 8))
    g = np.linspace(0, 1, S)[:, None, None]
    px[:] = top * (1 - g) + bot * g
    img = Image.fromarray(px.astype("uint8"))
    d = ImageDraw.Draw(img, "RGBA")
    # Luna con halo
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((560, 120, 900, 460), fill=(180, 200, 255, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img.paste(glow, (0, 0), glow)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse((650, 210, 810, 370), fill=(222, 228, 238, 255))
    # Pinos
    def pine(cx, base, h, w, col):
        for k in range(4):
            y1 = base - h + k * h * 0.2
            y2 = base - h * 0.45 + k * h * 0.2
            ww = w * (0.45 + k * 0.18)
            d.polygon([(cx, y1), (cx - ww, y2), (cx + ww, y2)], fill=col)
        d.rectangle((cx - w * 0.06, base - h * 0.1, cx + w * 0.06, base + 20), fill=col)
    for cx, h, w, c in [(120, 520, 230, (5, 8, 14, 255)), (300, 640, 260, (4, 6, 11, 255)), (880, 600, 250, (4, 6, 11, 255)), (980, 480, 200, (5, 8, 14, 255))]:
        pine(cx, 960, h, w, c)
    # El Esbelto: una figura alta y delgada entre los pinos
    d.rounded_rectangle((590, 480, 626, 940), radius=16, fill=(10, 10, 14, 255))
    d.ellipse((586, 430, 630, 490), fill=(14, 14, 18, 255))
    # Cono de linterna y Alex
    cone = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cone)
    cd.polygon([(300, 830), (760, 650), (760, 960)], fill=(255, 240, 190, 90))
    cone = cone.filter(ImageFilter.GaussianBlur(14))
    img.paste(cone, (0, 0), cone)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse((246, 700, 330, 784), fill=(70, 50, 40, 255))
    d.rounded_rectangle((236, 770, 340, 930), radius=28, fill=(50, 130, 80, 255))
    d.rectangle((250, 920, 280, 990), fill=(40, 50, 90, 255)); d.rectangle((298, 920, 328, 990), fill=(40, 50, 90, 255))
    d.ellipse((318, 806, 346, 834), fill=(255, 245, 200, 255))
    out = img
    if maskable:   # zona segura: el dibujo ocupa el 80% central
        canvas = Image.new("RGB", (S, S), (3, 5, 12))
        small = img.resize((int(S * 0.8), int(S * 0.8)), Image.LANCZOS)
        canvas.paste(small, (int(S * 0.1), int(S * 0.1)))
        out = canvas
    return out.resize((size, size), Image.LANCZOS)


make(512).save(os.path.join(OUT, "icon-512.png"))
make(192).save(os.path.join(OUT, "icon-192.png"))
make(512, True).save(os.path.join(OUT, "icon-maskable-512.png"))
make(180).save(os.path.join(OUT, "apple-touch-icon.png"))
print("iconos listos en", os.path.abspath(OUT))
