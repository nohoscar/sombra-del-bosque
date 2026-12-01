"""Audio de la apertura: voces del juego + ambiente + pasos + sustos, hechos con numpy.

Uso (desde tools/cine):  python audio.py
Lee out/apertura_mudo.mp4 y escribe out/apertura.wav y out/apertura.mp4 (con audio).
"""
import math
import os
import subprocess
import wave
import numpy as np

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "out")
AUD = os.path.join(HERE, "..", "..", "public", "audio")
SR = 44100
STARTS = [0.0, 7.9, 19.5]          # igual que opening.py
TOTAL = 28.9
VOICE_AT = 0.9
R = np.random.default_rng(7)


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


N = int(TOTAL * SR)
T = np.arange(N, dtype=np.float32) / SR


def place(buf, sig, at, gain=1.0, pan=0.0):
    """Suma sig (n,2) o (n,) en buf desde el segundo `at`. pan -1..1."""
    i = int(at * SR)
    if sig.ndim == 1:
        l = math.cos((pan + 1) * math.pi / 4)
        r = math.sin((pan + 1) * math.pi / 4)
        sig = np.stack([sig * l * 1.414, sig * r * 1.414], 1)
    j = min(N, i + len(sig))
    if j <= i:
        return
    buf[i:j] += sig[:j - i] * gain


def band_noise(n, lo, hi):
    spec = np.fft.rfft(R.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n).astype(np.float32)
    return x / (np.abs(x).max() + 1e-6)


def env_smooth(x):
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- capas
music = np.zeros((N, 2), np.float32)   # todo lo que se baja cuando hablan
fx = np.zeros((N, 2), np.float32)      # pasos, sustos
voice = np.zeros((N, 2), np.float32)

# bosque de fondo (el mp3 del juego), en bucle
amb = decode(os.path.join(AUD, "ambience_forest.mp3"))
reps = int(np.ceil(N / len(amb)))
amb = np.tile(amb, (reps, 1))[:N]
music += amb * 0.22

# viento con ondas lentas, distinto en cada oido
for ch in (0, 1):
    w = band_noise(N, 70, 520)
    lfo = 0.55 + 0.45 * np.sin(2 * math.pi * (0.07 + 0.03 * ch) * T + ch * 2.0)
    music[:, ch] += w * lfo * 0.16

# grillos en la toma 1 (se apagan al entrar al bosque)
cr = np.zeros(N, np.float32)
t0 = 0.0
while t0 < 8.4:
    for k in range(3):
        a = int((t0 + k * 0.085) * SR)
        n = int(0.05 * SR)
        tt = np.arange(n) / SR
        cr[a:a + n] += np.sin(2 * math.pi * 4400 * tt) * np.sin(math.pi * tt / 0.05) * 0.5
    t0 += 0.55 + R.random() * 0.12
cr *= np.clip(1 - (T - 6.5) / 2.0, 0, 1) * np.clip(T / 1.0, 0, 1)
place(music, cr, 0, 0.05, -0.4)
cr2 = np.roll(cr, int(0.21 * SR))
place(music, cr2, 0, 0.04, 0.5)

# colchon grave en la menor (A, C, E) que sube en el bosque
pad = np.zeros(N, np.float32)
for f0, g in ((55.0, 1.0), (110.0, 0.7), (130.81, 0.45), (164.81, 0.35)):
    vib = 1 + 0.002 * np.sin(2 * math.pi * 0.2 * T + f0)
    pad += np.sin(2 * math.pi * f0 * T * vib) * g
pad /= 3.0
pad_env = np.interp(T, [0, 3, 7.9, 14.6, 17.1, 17.7, 22, 26.5, 28.9],
                    [0.0, 0.05, 0.08, 0.14, 0.14, 0.0, 0.07, 0.10, 0.0]).astype(np.float32)
place(music, pad * pad_env, 0, 1.0)

# pasos de Alex en la toma 2
base = STARTS[1]
step_t = 0.45
n = int(0.16 * SR)
tt = np.arange(n) / SR
for k in range(13):
    tl = 0.5 + k * step_t
    if tl > 6.3:
        break
    prog = (tl - 0.2) / 6.0
    pan = -1.0 + 0.85 * min(1, max(0, prog))
    g = 0.10 + 0.30 * min(1, max(0, prog))
    crunch = band_noise(n, 300, 2400) * np.exp(-tt / 0.03)
    thump = np.sin(2 * math.pi * 70 * tt) * np.exp(-tt / 0.05)
    place(fx, crunch * 0.6 + thump * 0.8, base + tl, g, pan)

# el Esbelto: tono desafinado que sube con "Algo alto", corte seco con "Quieto"
a_in, a_out = base + 6.7, base + 9.2
tone = (np.sin(2 * math.pi * 880 * T) + np.sin(2 * math.pi * 887 * T)) * 0.5
tone *= np.interp(T, [a_in - 0.1, a_in + 0.8, a_out - 0.05, a_out], [0, 1, 1, 0]).astype(np.float32)
place(fx, tone, 0, 0.035, 0.5)
sub = np.sin(2 * math.pi * 38 * T) * np.interp(T, [a_in - 0.3, a_out], [0, 1]).astype(np.float32) * (T < a_out)
place(fx, sub, 0, 0.22)
# silencio justo cuando se corta la linterna: baja todo el ambiente
duck_cut = np.ones(N, np.float32)
c0, c1 = int(a_out * SR), int((a_out + 0.65) * SR)
duck_cut[c0:c1] = 0.08
duck_cut = np.convolve(duck_cut, np.ones(2205) / 2205, mode="same")
music *= duck_cut[:, None]
# golpe grave despues del silencio
n = int(1.6 * SR)
tt = np.arange(n) / SR
hit = np.sin(2 * math.pi * 46 * tt * (1 - 0.15 * tt)) * np.exp(-tt / 0.45)
hit += band_noise(n, 60, 500) * np.exp(-tt / 0.12) * 0.5
place(fx, hit, a_out + 0.7, 0.55)

# toma 3: latido, rechinido de la ventana y cortina
b3 = STARTS[2]
for k in range(40):
    tb = b3 + 2.0 + k * (0.95 - 0.0035 * k)
    if tb > b3 + 8.6:
        break
    g = 0.04 + 0.16 * min(1, (tb - b3 - 2.0) / 6.0)
    n = int(0.18 * SR)
    tt = np.arange(n) / SR
    beat = np.sin(2 * math.pi * 58 * tt) * np.exp(-tt / 0.06)
    place(fx, beat, tb, g)
    place(fx, beat, tb + 0.19, g * 0.7)
cr_t = b3 + 7.15
n = int(1.1 * SR)
tt = np.arange(n) / SR
freq = 190 - 95 * (tt / 1.1)
creak = np.sin(2 * math.pi * np.cumsum(freq) / SR) + 0.5 * np.sin(2 * math.pi * np.cumsum(freq * 2.02) / SR)
creak = creak * (0.6 + 0.4 * np.sin(2 * math.pi * 17 * tt)) * np.interp(tt, [0, 0.1, 0.9, 1.1], [0, 1, 0.8, 0])
creak += band_noise(n, 600, 3000) * 0.25 * np.interp(tt, [0, 0.1, 0.9, 1.1], [0, 1, 0.8, 0])
place(fx, creak.astype(np.float32), cr_t, 0.2, -0.2)
gust = band_noise(int(2.2 * SR), 120, 900) * np.sin(np.linspace(0, math.pi, int(2.2 * SR))) ** 2
place(fx, gust, b3 + 7.1, 0.35)
for k in range(5):
    n = int(0.3 * SR)
    tt = np.arange(n) / SR
    fl = band_noise(n, 150, 900) * np.exp(-tt / 0.1)
    place(fx, fl, b3 + 7.4 + k * 0.33, 0.12, -0.3)

# voces
for key, st in (("op_1", STARTS[0]), ("op_2", STARTS[1]), ("op_3", STARTS[2])):
    v = decode(os.path.join(AUD, "voz", key + ".mp3"))
    place(voice, v, st + VOICE_AT, 1.0)

# baja el fondo cuando alguien habla
vact = (np.abs(voice).max(axis=1) > 0.02).astype(np.float32)
vact = np.convolve(vact, np.ones(int(0.35 * SR)) / int(0.35 * SR), mode="same")
duck = 1 - 0.45 * np.clip(vact * 1.5, 0, 1)
mix = music * duck[:, None] + fx + voice * 1.1

# entrada y salida suaves, limite suave
mix *= np.interp(T, [0, 1.2, TOTAL - 1.2, TOTAL], [0, 1, 1, 0]).astype(np.float32)[:, None]
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
mix *= 0.89 / (np.abs(mix).max() + 1e-6)

wav = os.path.join(OUT, "apertura.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())

mudo = os.path.join(OUT, "apertura_mudo.mp4")
if os.path.exists(mudo):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mudo, "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", os.path.join(OUT, "apertura.mp4")], check=True)
    print("apertura.mp4 listo")
else:
    print("falta apertura_mudo.mp4; solo se hizo el wav")

