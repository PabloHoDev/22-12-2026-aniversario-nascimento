"""Trilha original (piano de balada em Ré maior) + efeitos sonoros do vídeo "22/12".

Gera dois arquivos em out/:
  audio-completo.wav  -> trilha original + efeitos
  audio-efeitos.wav   -> só efeitos (para usar a música oficial pela biblioteca do Instagram)

A melodia é composta para este vídeo; não reproduz música de terceiros.
"""
import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
SR = 48000
DUR = 67.0
N = int(SR * DUR)
rng = np.random.default_rng(22)

BPM = 70
BEAT = 60 / BPM
BAR = 4 * BEAT


def mf(m):
    return 440.0 * 2 ** ((m - 69) / 12)


NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def n(s):
    name, octv = s[:-1], int(s[-1])
    return 12 * (octv + 1) + NOTE[name]


class Bus:
    def __init__(self):
        self.L = np.zeros(N)
        self.R = np.zeros(N)

    def add(self, x, t0, pan=0.5, g=1.0):
        s = int(t0 * SR)
        if s >= N:
            return
        e = min(N, s + len(x))
        x = x[: e - s] * g
        self.L[s:e] += x * np.cos(pan * np.pi / 2)
        self.R[s:e] += x * np.sin(pan * np.pi / 2)


def piano(m, dur, vel=0.5):
    f = mf(m)
    ln = int((dur + 1.6) * SR)
    t = np.arange(ln) / SR
    x = np.zeros(ln)
    for h in range(1, 8):
        fh = f * h * (1 + 0.0004 * h * h)
        if fh > SR / 2.2:
            break
        a = (1 / h ** 1.25) * (1.0 if h == 1 else 0.8)
        dec = 0.9 + h * 0.9 + f / 900
        x += a * np.sin(2 * np.pi * fh * t + h) * np.exp(-t * dec / 2.2)
    att = np.minimum(t / 0.004, 1)
    rel = np.clip((dur + 0.25 - t) / 0.25, 0, 1) ** 2 * 0.85 + 0.15 * np.exp(-np.maximum(t - dur, 0) * 3)
    hammer = rng.standard_normal(ln) * np.exp(-t * 300) * 0.04
    return (x * att * rel + hammer) * vel * (0.7 + 0.3 * (1 - (m - 40) / 60))


def pad(ms, dur, vel=0.12):
    ln = int((dur + 1.5) * SR)
    t = np.arange(ln) / SR
    x = np.zeros(ln)
    for m in ms:
        for det in (-0.003, 0.0, 0.003):
            fr = mf(m) * (1 + det)
            x += np.sin(2 * np.pi * fr * t + m) + 0.18 * np.sin(4 * np.pi * fr * t)
    env = np.minimum(t / 1.2, 1) * np.clip((dur + 1.5 - t) / 1.5, 0, 1)
    return x * env * vel / (len(ms) * 3)


def bass(m, dur, vel=0.35):
    ln = int((dur + 0.6) * SR)
    t = np.arange(ln) / SR
    f = mf(m)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    env = np.minimum(t / 0.02, 1) * np.exp(-t * 0.6) * np.clip((dur + 0.6 - t) / 0.6, 0, 1)
    return x * env * vel


def kick(vel=0.5):
    t = np.arange(int(0.4 * SR)) / SR
    f = 50 + 70 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * vel


def shaker(vel=0.05):
    t = np.arange(int(0.08 * SR)) / SR
    x = np.diff(rng.standard_normal(len(t) + 1))
    return x * np.exp(-t * 60) * vel


# --------------------------------------------------------------- harmonia
# (acordes por compasso: baixo + vozes)
CH = {
    "D": ("D2", ["A3", "D4", "F#4", "C#5"]),
    "Bm": ("B1", ["F#3", "B3", "D4", "A4"]),
    "G": ("G1", ["D3", "G3", "B3", "F#4"]),
    "A": ("A1", ["E3", "A3", "C#4", "E4"]),
    "Asus": ("A1", ["E3", "A3", "D4", "E4"]),
    "Em": ("E2", ["B2", "E3", "G3", "D4"]),
    "D/F#": ("F#1", ["A3", "D4", "F#4", "A4"]),
}
PROG = ["D", "Bm", "G", "A", "D", "Bm", "G", "Asus",
        "Em", "Asus",
        "G", "D/F#", "Em", "A", "G", "D/F#", "Em",
        "A", "G", "D"]

MELODY = {  # compasso -> notas em colcheias ("." = sustenta, "-" = pausa)
    10: "D5 . B4 . A4 B4 D5 .",
    11: "E5 . D5 . A4 . F#4 .",
    12: "G4 A4 B4 . E5 . D5 .",
    13: "C#5 . A4 . . . E4 .",
    14: "D5 . B4 . A4 B4 G5 .",
    15: "F#5 . E5 . D5 . A4 .",
    16: "B4 . G4 . E5 . D5 C#5",
    17: "A4 . . . E5 . C#5 .",
    18: "B4 . . . A4 . . .",
    19: "D5 . . . . . . .",
}


def music():
    bus = Bus()
    for b, name in enumerate(PROG):
        t0 = b * BAR
        if t0 >= DUR:
            break
        root, voices = CH[name]
        night = b < 10
        last = b == len(PROG) - 1
        vel = 0.20 if b < 4 else 0.25 if night else 0.32
        if last:
            for i, v in enumerate([root] + voices):
                bus.add(piano(n(v) if i else n(v) + 12, 3.6, 0.32), t0 + i * 0.05, 0.35 + 0.08 * i)
        else:
            # arpejo em colcheias
            seq = [0, 1, 2, 3, 2, 1, 2, 3]
            low = n(root) + (12 if night else 12)
            bus.add(piano(low, BAR * 0.95, vel * 1.1), t0, 0.45)
            for k, idx in enumerate(seq):
                if k == 0:
                    continue
                bus.add(piano(n(voices[idx]), BEAT * 0.9, vel * (0.85 if k % 2 else 1.0)), t0 + k * BEAT / 2, 0.3 + 0.12 * idx)
        if b >= 8:
            bus.add(pad([n(v) for v in voices], BAR, 0.10 if b < 10 else 0.13), t0, 0.5)
        if b >= 10:
            bus.add(bass(n(root), BAR * 0.98, 0.32), t0, 0.5)
        if 14 <= b <= 18:
            for beat in (0, 2):
                bus.add(kick(0.28), t0 + beat * BEAT, 0.5)
            for k in range(8):
                bus.add(shaker(0.035 if k % 2 else 0.02), t0 + k * BEAT / 2, 0.7)
        if b in MELODY:
            toks = MELODY[b].split()
            for k, tk in enumerate(toks):
                if tk in (".", "-"):
                    continue
                ln = 1
                while k + ln < len(toks) and toks[k + ln] == ".":
                    ln += 1
                dur = ln * BEAT / 2
                bus.add(piano(n(tk) + 12, dur, 0.17), t0 + k * BEAT / 2, 0.55)
                bus.add(piano(n(tk), dur, 0.22), t0 + k * BEAT / 2, 0.5)
    return bus


# ---------------------------------------------------------------- efeitos


def click(vel):
    ln = int(0.03 * SR)
    t = np.arange(ln) / SR
    x = np.diff(rng.standard_normal(ln + 1)) * np.exp(-t * 260)
    x += np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 400) * 0.3
    return x * vel


def tone(f, dur, vel, dec=6.0):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * dec) * np.minimum(t / 0.003, 1) * vel


def sweep(f0, f1, dur, vel):
    t = np.arange(int(dur * SR)) / SR
    f = f0 + (f1 - f0) * (t / dur) ** 1.5
    noise = np.diff(rng.standard_normal(len(t) + 1)) * 0.25
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6 + noise * np.sin(np.pi * t / dur)
    return x * np.sin(np.pi * t / dur) ** 2 * vel


def buzz(dur=0.32, vel=0.25):
    t = np.arange(int(dur * SR)) / SR
    x = np.sin(2 * np.pi * 165 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * t)))
    return x * vel * np.minimum(t / 0.01, 1) * np.clip((dur - t) / 0.03, 0, 1)


def chirp(vel):
    t = np.arange(int(0.12 * SR)) / SR
    f = 3800 + 1400 * np.sin(np.pi * t / 0.12) + 300 * np.sin(2 * np.pi * 40 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.12) ** 2 * vel


def whoosh(dur, vel):
    ln = int(dur * SR)
    t = np.arange(ln) / SR
    x = rng.standard_normal(ln)
    y = np.zeros(ln)
    a = 0.0
    for i in range(ln):  # passa-baixa simples que abre com o tempo
        k = 0.02 + 0.25 * (t[i] / dur)
        a += k * (x[i] - a)
        y[i] = a
    return y * np.sin(np.pi * t / dur) ** 2 * vel


def sfx():
    bus = Bus()
    # teclado de madrugada
    t = 7.3
    while t < 14.6:
        bus.add(click(rng.uniform(0.05, 0.11)), t, rng.uniform(0.35, 0.65))
        t += rng.choice([0.07, 0.09, 0.11, 0.13, 0.35]) if rng.random() > 0.08 else 0.6
    # relógio: tique e virada para 03:00
    for tt in (14.9, 15.6):
        bus.add(tone(2400, 0.05, 0.06, 80), tt, 0.5)
    bus.add(tone(1318.5, 1.6, 0.10, 2.2), 16.1, 0.45)
    bus.add(tone(1975.5, 1.6, 0.06, 2.4), 16.1, 0.55)
    # passagem da noite para o dia
    bus.add(whoosh(2.4, 0.10), 28.8, 0.5)
    for tt in (31.2, 31.5, 32.8, 33.0, 37.2, 38.9, 39.1):
        bus.add(chirp(0.035), tt, rng.uniform(0.2, 0.8))
    # notificação
    bus.add(tone(1046.5, 0.25, 0.14, 14), 35.0, 0.5)
    bus.add(tone(1568.0, 0.45, 0.12, 9), 35.12, 0.5)
    bus.add(buzz(0.3, 0.12), 35.0, 0.5)
    # digitando e enviando
    for a, b, send in ((40.8, 43.4, 43.9), (49.9, 53.3, 53.8)):
        tt = a
        while tt < b:
            bus.add(click(rng.uniform(0.025, 0.045)), tt, 0.5)
            tt += rng.uniform(0.09, 0.16)
        bus.add(sweep(500, 1900, 0.35, 0.09), send, 0.5)
    # celulares que vibram e respostas
    bus.add(buzz(0.35, 0.16), 45.25, 0.5)
    bus.add(buzz(0.35, 0.16), 55.45, 0.5)
    bus.add(tone(880, 0.3, 0.10, 10), 47.7, 0.5)
    bus.add(tone(1318.5, 0.4, 0.08, 8), 47.78, 0.5)
    bus.add(tone(988, 0.25, 0.10, 12), 58.0, 0.5)
    # sino suave na frase final
    bus.add(tone(1174.7, 2.5, 0.07, 1.6), 63.4, 0.4)
    bus.add(tone(1760.0, 2.5, 0.05, 1.8), 63.45, 0.6)
    return bus


def reverb(L, R, secs=2.4, wet=0.22):
    ln = int(secs * SR)
    t = np.arange(ln) / SR
    irs = [rng.standard_normal(ln) * np.exp(-t * 3.2) for _ in range(2)]
    out = []
    size = 1 << int(np.ceil(np.log2(N + ln)))
    for x, ir in zip((L, R), irs):
        ir[0] = 0
        y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:N]
        y /= np.sqrt((ir ** 2).sum())
        out.append(x * (1 - wet) + y * wet)
    return out


def write(path, L, R, peak=0.89):
    fade = np.minimum(np.arange(N) / SR / 0.6, 1) * np.clip((DUR - np.arange(N) / SR) / 2.5, 0, 1)
    L, R = L * fade, R * fade
    sc = peak / max(np.abs(L).max(), np.abs(R).max(), 1e-9)
    o = (np.stack([L, R], 1) * sc * 32767).astype(np.int16)
    w = wave.open(path, "w")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(o.tobytes())
    w.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    m = music()
    mL, mR = reverb(m.L, m.R, 2.6, 0.30)
    e = sfx()
    eL, eR = reverb(e.L, e.R, 1.2, 0.12)
    write(os.path.join(OUT, "audio-completo.wav"), mL + eL * 1.0, mR + eR * 1.0)
    write(os.path.join(OUT, "audio-efeitos.wav"), eL, eR, peak=0.6)
    print("ok")


if __name__ == "__main__":
    main()
