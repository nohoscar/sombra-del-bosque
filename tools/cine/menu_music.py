"""Musica del menu (loop de 48 s): viento, grillos, colchon grave y la melodia
de caja de musica que tambien suena en el final. Sale en public/audio/menu.mp3.
Uso: python menu_music.py
"""
import math
import os
import subprocess
import numpy as np
import mixlib

DUR = 48.0
OUT = os.path.join(os.path.dirname(__file__), "out")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def bell(mix, at, f, gain=0.07, dur=3.2, pan=0.0):
    n = int(dur * mixlib.SR)
    tt = np.arange(n) / mixlib.SR
    s = (np.sin(2 * math.pi * f * tt) + 0.25 * np.sin(2 * math.pi * 2.76 * f * tt) * np.exp(-tt / 0.25)
         + 0.1 * np.sin(2 * math.pi * 5.4 * f * tt) * np.exp(-tt / 0.1)) * np.exp(-tt / 1.1)
    s *= np.minimum(1, tt / 0.006)
    mix.place(mix.music, s.astype(np.float32), at, gain, pan)


def main():
    os.makedirs(OUT, exist_ok=True)
    mix = mixlib.Mix(DUR)
    mix.ambience(0.12)
    mix.wind(0.09)
    mix.crickets(0, DUR, 0.025)
    mix.pad([(0, 0.07), (DUR, 0.07)])
    # La melodia de Tommy: la misma que cierra el final, lenta y con huecos
    tema = [(2.0, 440.0), (4.4, 523.25), (6.8, 659.25), (9.8, 587.33), (12.6, 523.25), (16.0, 440.0),
            (22.0, 392.0), (24.4, 440.0), (26.8, 523.25), (30.0, 440.0), (33.0, 329.63),
            (38.0, 440.0), (40.4, 659.25), (42.8, 587.33)]
    for i, (t, f) in enumerate(tema):
        bell(mix, t, f * 2, 0.045, 3.4, pan=-0.3 if i % 2 else 0.3)
        if i % 3 == 0:
            bell(mix, t + 0.02, f, 0.04, 3.4)
    for t in (19.0, 35.5):
        mix.whisper(1 + int(t) % 3, t, 0.12, 0.7 if t < 30 else -0.7)
    wav = os.path.join(OUT, "menu.wav")
    mix.render(wav, fade_in=0.05, fade_out=0.05)
    mp3 = os.path.join(REPO, "public", "audio", "menu.mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "96k", mp3], check=True)
    print("listo", mp3, round(os.path.getsize(mp3) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
