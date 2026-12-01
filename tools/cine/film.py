"""Corredor de peliculas.  Desde tools/cine:

  python film.py n1 still            cuadros de prueba  -> out/n1/still_*.png
  python film.py n1 audio            mezcla de audio    -> out/n1/n1.wav
  python film.py n1 render           video en 576, 720 y 1080 -> out/n1/n1_576.mp4 ...
  python film.py n1 render 576       solo una calidad

Cada pelicula vive en films/<nombre>.py y define:
  SHOTS   lista de tomas (objetos con dur y frame(t); opcional fade_in/fade_out/grain)
  SUBS    lista de (inicio, fin, texto) en segundos globales (subtitulos)
  audio(mix, starts)   llena la mezcla; starts[i] = segundo en que empieza la toma i
  STILLS  lista de (toma, segundo) para los cuadros de prueba
"""
import importlib
import os
import sys
import numpy as np
import cv2
import engine as E
from engine import W, H, FPS
import mixlib

QUALITIES = {576: 1.0, 720: 1280 / 1024, 1080: 1920 / 1024}
CRF = {576: 26, 720: 27, 1080: 28}
SUB_Y = 74


def starts_of(shots):
    out, s = [], 0.0
    for sh in shots:
        out.append(s)
        s += sh.dur
    return out, s


def sub_alpha(t, a, b):
    return E.smooth((t - a) / 0.5) * (1 - E.smooth((t - (b - 0.5)) / 0.5))


def draw_subs(f, g, subs):
    for a, b, text in subs:
        al = sub_alpha(g, a, b)
        if al > 0:
            E.put_text(f, text, SUB_Y, 24, al, True)


def fade_of(sh, t):
    fi, fo = getattr(sh, "fade_in", 0.6), getattr(sh, "fade_out", 0.6)
    return E.smooth(t / max(1e-3, fi)) * (1 - E.smooth((t - (sh.dur - fo)) / max(1e-3, fo)))


def frames(film, scales):
    starts, total = starts_of(film.SHOTS)
    for si, sh in enumerate(film.SHOTS):
        n = int(sh.dur * FPS)
        for i in range(n):
            t = i / FPS
            g = starts[si] + t
            f = sh.frame(t).astype(np.float32)
            base = E.finish(f, g, fade=fade_of(sh, t), grain=getattr(sh, "grain", 0.03))
            out = {}
            for q, sc in scales.items():
                fl = E.upscale(base, sc).astype(np.float32)
                draw_subs(fl, g, film.SUBS)
                out[q] = np.clip(fl, 0, 255).astype(np.uint8)
            yield out


def main():
    name, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "still")
    film = importlib.import_module("films." + name)
    outdir = os.path.join(os.path.dirname(__file__), "out", name)
    os.makedirs(outdir, exist_ok=True)
    starts, total = starts_of(film.SHOTS)
    wav = os.path.join(outdir, name + ".wav")
    if mode == "still":
        for si, t in film.STILLS:
            sh = film.SHOTS[si]
            g = starts[si] + t
            f = sh.frame(t).astype(np.float32)
            img = E.finish(f, g, grain=0.02)
            fl = img.astype(np.float32)
            draw_subs(fl, g, film.SUBS)
            cv2.imwrite(os.path.join(outdir, f"still_{si}_{t:.1f}.png"), np.clip(fl, 0, 255).astype(np.uint8)[:, :, ::-1])
        print("cuadros listos en", outdir)
    elif mode == "audio":
        mix = mixlib.Mix(total)
        film.audio(mix, starts)
        mix.render(wav)
        print("audio listo", round(total, 1), "s")
    elif mode == "render":
        if not os.path.exists(wav):
            sys.exit("Primero: python film.py %s audio" % name)
        qs = {int(x): QUALITIES[int(x)] for x in sys.argv[3:]} if len(sys.argv) > 3 else dict(QUALITIES)
        vids = {q: E.Video(os.path.join(outdir, f"{name}_{q}.mp4"), audio=wav, crf=CRF[q], scale=sc) for q, sc in qs.items()}
        for fr in frames(film, qs):
            for q, img in fr.items():
                vids[q].write(img)
        for v in vids.values():
            v.close()
        print("video listo", round(total, 1), "s")


if __name__ == "__main__":
    main()
