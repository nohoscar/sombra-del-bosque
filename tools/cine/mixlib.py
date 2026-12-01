"""Mezcla de audio para las cinematicas: voces del juego + ambiente y efectos hechos con numpy.

Uso tipico dentro de una pelicula (films/xxx.py):

    def audio(mix, starts):
        mix.ambience(0.2); mix.wind(0.14)
        mix.voice("c2_1", starts[0] + 0.9)
        mix.hit(starts[0] + 8, 0.5)
"""
import math
import os
import subprocess
import wave
import numpy as np

HERE = os.path.dirname(__file__)
AUD = os.path.join(HERE, "..", "..", "public", "audio")
SR = 44100
R = np.random.default_rng(11)

_cache = {}


def decode(path):
    if path in _cache:
        return _cache[path]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    _cache[path] = a
    return a


def voice_path(key):
    return os.path.join(AUD, "voz", key + ".mp3")


def voice_dur(key):
    return len(decode(voice_path(key))) / SR


def band_noise(n, lo, hi):
    spec = np.fft.rfft(R.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n).astype(np.float32)
    return x / (np.abs(x).max() + 1e-6)


class Mix:
    def __init__(self, total):
        self.total = total
        self.N = int(total * SR)
        self.T = np.arange(self.N, dtype=np.float32) / SR
        self.music = np.zeros((self.N, 2), np.float32)   # fondo: se baja cuando hablan
        self.fx = np.zeros((self.N, 2), np.float32)
        self.voice_buf = np.zeros((self.N, 2), np.float32)
        self.cuts = []                                   # (a, b, nivel) silencios del fondo

    # ------------------------------------------------------------ base
    def place(self, buf, sig, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i < 0:
            sig = sig[-i:]
            i = 0
        if sig.ndim == 1:
            l = math.cos((pan + 1) * math.pi / 4) * 1.414
            r = math.sin((pan + 1) * math.pi / 4) * 1.414
            sig = np.stack([sig * l, sig * r], 1)
        j = min(self.N, i + len(sig))
        if j > i:
            buf[i:j] += sig[:j - i] * gain

    def env(self, points):
        xs, ys = zip(*points)
        return np.interp(self.T, xs, ys).astype(np.float32)

    # ------------------------------------------------------------ voces
    def voice(self, key, at, gain=1.0, fx=None, pan=0.0):
        v = decode(voice_path(key))
        if fx == "radio":
            v = self._radio(v)
        self.place(self.voice_buf, v, at, gain, pan)
        return len(v) / SR

    def _radio(self, v):
        out = np.zeros_like(v)
        for ch in (0, 1):
            x = v[:, ch]
            spec = np.fft.rfft(x)
            f = np.fft.rfftfreq(len(x), 1 / SR)
            spec[(f < 380) | (f > 3000)] = 0
            y = np.fft.irfft(spec, len(x)).astype(np.float32)
            y = np.tanh(y * 3.0) * 0.6
            y += band_noise(len(y), 1500, 7000) * 0.05
            gate = (np.random.default_rng(3).random(len(y) // 2000 + 1) > 0.06).astype(np.float32)
            y *= np.repeat(gate, 2000)[:len(y)]
            out[:, ch] = y
        return out

    def whisper(self, n, at, gain=0.5, pan=0.0):
        p = os.path.join(AUD, f"whisper_{n}.mp3")
        self.place(self.fx, decode(p), at, gain, pan)

    # ------------------------------------------------------------ ambientes
    def ambience(self, gain=0.22):
        amb = decode(os.path.join(AUD, "ambience_forest.mp3"))
        amb = np.tile(amb, (int(np.ceil(self.N / len(amb))), 1))[:self.N]
        self.music += amb * gain

    def wind(self, gain=0.15, lo=70, hi=520):
        for ch in (0, 1):
            w = band_noise(self.N, lo, hi)
            lfo = 0.55 + 0.45 * np.sin(2 * math.pi * (0.07 + 0.03 * ch) * self.T + ch * 2.0)
            self.music[:, ch] += w * lfo * gain

    def pad(self, points, freqs=(55.0, 110.0, 130.81, 164.81), gains=(1.0, 0.7, 0.45, 0.35), master=1.0):
        pad = np.zeros(self.N, np.float32)
        for f0, g in zip(freqs, gains):
            vib = 1 + 0.002 * np.sin(2 * math.pi * 0.2 * self.T + f0)
            pad += np.sin(2 * math.pi * f0 * self.T * vib) * g
        pad /= max(1.0, sum(gains) / 1.4)
        self.place(self.music, pad * self.env(points), 0, master)

    def crickets(self, a, b, gain=0.05):
        cr = np.zeros(self.N, np.float32)
        t0 = a
        while t0 < b - 0.3:
            for k in range(3):
                i = int((t0 + k * 0.085) * SR)
                n = int(0.05 * SR)
                tt = np.arange(n) / SR
                if i + n < self.N:
                    cr[i:i + n] += np.sin(2 * math.pi * 4400 * tt) * np.sin(math.pi * tt / 0.05) * 0.5
            t0 += 0.55 + R.random() * 0.12
        cr *= self.env([(a, 0), (a + 1, 1), (b - 1.5, 1), (b, 0)])
        self.place(self.music, cr, 0, gain, -0.4)
        self.place(self.music, np.roll(cr, int(0.21 * SR)), 0, gain * 0.8, 0.5)

    def fire(self, a, b, gain=0.12, pan=0.0):
        n = int((b - a) * SR)
        base = band_noise(n, 200, 2500) * (0.5 + 0.5 * np.abs(band_noise(n, 1, 9)))
        pops = np.zeros(n, np.float32)
        for _ in range(int((b - a) * 7)):
            i = int(R.random() * (n - 800))
            pops[i:i + 400] += band_noise(400, 800, 5000) * np.exp(-np.arange(400) / 90.0) * R.random()
        sig = base * 0.35 + pops
        sig *= np.interp(np.arange(n) / SR, [0, 1, (b - a) - 1, (b - a)], [0, 1, 1, 0]).astype(np.float32)
        self.place(self.music, sig, a, gain, pan)

    def static(self, a, b, gain=0.1, pan=0.0):
        n = int((b - a) * SR)
        sig = band_noise(n, 500, 9000) * (0.6 + 0.4 * np.sign(band_noise(n, 1, 14)))
        sig *= np.interp(np.arange(n) / SR, [0, 0.3, (b - a) - 0.3, (b - a)], [0, 1, 1, 0]).astype(np.float32)
        self.place(self.fx, sig, a, gain, pan)

    # ------------------------------------------------------------ efectos
    def steps(self, times, g0=0.12, g1=0.35, pan0=0.0, pan1=0.0, heavy=False):
        n = int(0.16 * SR)
        tt = np.arange(n) / SR
        m = max(1, len(times) - 1)
        for k, tm in enumerate(times):
            u = k / m
            crunch = band_noise(n, 300, 2400) * np.exp(-tt / 0.03)
            thump = np.sin(2 * math.pi * (60 if heavy else 70) * tt) * np.exp(-tt / (0.07 if heavy else 0.05))
            self.place(self.fx, crunch * 0.6 + thump * (1.1 if heavy else 0.8), tm, g0 + (g1 - g0) * u, pan0 + (pan1 - pan0) * u)

    def hit(self, at, gain=0.55, f=46):
        n = int(1.6 * SR)
        tt = np.arange(n) / SR
        h = np.sin(2 * math.pi * f * tt * (1 - 0.15 * tt)) * np.exp(-tt / 0.45)
        h += band_noise(n, 60, 500) * np.exp(-tt / 0.12) * 0.5
        self.place(self.fx, h.astype(np.float32), at, gain)

    def riser(self, a, b, gain=0.2, f0=300, f1=1400):
        n = int((b - a) * SR)
        tt = np.arange(n) / SR
        fr = f0 + (f1 - f0) * (tt / (b - a)) ** 2
        s = np.sin(2 * math.pi * np.cumsum(fr) / SR) * 0.5 + band_noise(n, 400, 6000) * 0.35
        s *= (tt / (b - a)) ** 2
        self.place(self.fx, s.astype(np.float32), a, gain)

    def heart(self, a, b, g0=0.05, g1=0.2, bpm0=60, bpm1=95, pan=0.0):
        t = a
        n = int(0.18 * SR)
        tt = np.arange(n) / SR
        beat = np.sin(2 * math.pi * 58 * tt) * np.exp(-tt / 0.06)
        while t < b:
            u = (t - a) / max(1e-6, b - a)
            g = g0 + (g1 - g0) * u
            self.place(self.fx, beat, t, g, pan)
            self.place(self.fx, beat, t + 0.19, g * 0.7, pan)
            t += 60.0 / (bpm0 + (bpm1 - bpm0) * u)

    def creak(self, at, gain=0.2, dur=1.1, f0=190, f1=95):
        n = int(dur * SR)
        tt = np.arange(n) / SR
        fr = f0 + (f1 - f0) * (tt / dur)
        c = np.sin(2 * math.pi * np.cumsum(fr) / SR) + 0.5 * np.sin(2 * math.pi * np.cumsum(fr * 2.02) / SR)
        e = np.interp(tt, [0, 0.1, dur * 0.8, dur], [0, 1, 0.8, 0])
        c = c * (0.6 + 0.4 * np.sin(2 * math.pi * 17 * tt)) * e + band_noise(n, 600, 3000) * 0.25 * e
        self.place(self.fx, c.astype(np.float32), at, gain, -0.2)

    def gust(self, at, dur=2.2, gain=0.35):
        n = int(dur * SR)
        self.place(self.fx, band_noise(n, 120, 900) * np.sin(np.linspace(0, math.pi, n)) ** 2, at, gain)

    def tone(self, a, b, f=880, detune=7, gain=0.035, pan=0.0):
        e = self.env([(a - 0.1, 0), (a + 0.8, 1), (b - 0.05, 1), (b, 0)])
        s = (np.sin(2 * math.pi * f * self.T) + np.sin(2 * math.pi * (f + detune) * self.T)) * 0.5
        self.place(self.fx, s * e, 0, gain, pan)

    def sub(self, a, b, f=38, gain=0.22):
        e = self.env([(a - 0.3, 0), (b, 1)]) * (self.T < b)
        self.place(self.fx, np.sin(2 * math.pi * f * self.T) * e, 0, gain)

    def silence(self, a, b, level=0.08):
        self.cuts.append((a, b, level))

    # ------------------------------------------------------------ salida
    def render(self, path, fade_in=1.2, fade_out=1.2):
        duck_cut = np.ones(self.N, np.float32)
        for a, b, lv in self.cuts:
            duck_cut[int(a * SR):int(b * SR)] = lv
        duck_cut = np.convolve(duck_cut, np.ones(2205) / 2205, mode="same")
        vact = (np.abs(self.voice_buf).max(axis=1) > 0.02).astype(np.float32)
        vact = np.convolve(vact, np.ones(int(0.35 * SR)) / int(0.35 * SR), mode="same")
        duck = 1 - 0.45 * np.clip(vact * 1.5, 0, 1)
        mix = self.music * (duck * duck_cut)[:, None] + self.fx * duck_cut[:, None] ** 0.5 + self.voice_buf * 1.1
        mix *= np.interp(self.T, [0, fade_in, self.total - fade_out, self.total], [0, 1, 1, 0]).astype(np.float32)[:, None]
        mix = np.tanh(mix * 1.1) / np.tanh(1.1)
        mix *= 0.89 / (np.abs(mix).max() + 1e-6)
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((mix * 32767).astype("<i2").tobytes())
