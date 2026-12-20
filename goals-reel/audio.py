"""Synthesizes the reel's soundtrack from the timeline exported by render.mjs.

Usage: python3 audio.py info.json out.wav

Everything is generated here: a 128 BPM music bed (kick, clap, hats, bass, pad),
a crowd bed that follows the action, and the sound effects (ball strikes, net,
whistle, transition whooshes, goal impacts, risers).
"""
import json
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 48000
info = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
TOTAL = info["total"]
N = int(SR * (TOTAL + 0.6))
rng = np.random.default_rng(7)
segs = info["segments"]
events = info["events"]


def ta(n):
    return np.arange(n) / SR


def filt(x, kind, f, order=2):
    sos = butter(order, f, btype=kind, fs=SR, output="sos")
    return sosfilt(sos, x, axis=-1)


def noise(n):
    return rng.standard_normal(n)


def place(buf, x, t0, gain=1.0, pan=0.0):
    """Add mono x into stereo buf at time t0 with equal-power pan (-1..1)."""
    i = int(round(t0 * SR))
    if i < 0:
        x = x[-i:]
        i = 0
    if i >= buf.shape[1] or len(x) == 0:
        return
    n = min(len(x), buf.shape[1] - i)
    a = (pan + 1) * np.pi / 4
    buf[0, i:i + n] += x[:n] * gain * np.cos(a) * np.sqrt(2)
    buf[1, i:i + n] += x[:n] * gain * np.sin(a) * np.sqrt(2)


def env_curve(points):
    """Piecewise-linear envelope over the whole track from [(t, v), ...]."""
    tt = ta(N)
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return np.interp(tt, xs, ys)


# ------------------------------------------------------------------ timeline facts
def seg_of(kind):
    return [s for s in segs if s["type"] == kind]


live_goals = [e["t"] for e in events if e["type"] == "goal" and not e.get("slow")]
slow_goals = [e["t"] for e in events if e["type"] == "goal" and e.get("slow")]
replay = seg_of("replay")[0]
outro = seg_of("outro")[0]
shots = []
for g in live_goals:
    ks = [e["t"] for e in events if e["type"] == "kick" and not e.get("slow") and e["t"] < g]
    shots.append(ks[-1] if ks else g - 0.8)

# ------------------------------------------------------------------ music
BPM = 128
BEAT = 60 / BPM
BAR = 4 * BEAT


def kick_drum():
    n = int(0.45 * SR)
    t = ta(n)
    f = 44 + 80 * np.exp(-t * 30)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.0)
    click = filt(noise(n), "band", [1500, 6000]) * np.exp(-t * 320) * 0.35
    return np.tanh((x + click) * 1.8) * 0.9


def clap():
    n = int(0.32 * SR)
    t = ta(n)
    nz = filt(noise(n), "band", [900, 5200])
    env = np.zeros(n)
    for d in (0.0, 0.011, 0.022):
        i = int(d * SR)
        env[i:] += np.exp(-(t[: n - i]) * (90 if d < 0.02 else 20))
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 35) * 0.35
    return (nz * env * 0.5 + body) * 0.8


def hat(open_=False):
    n = int((0.22 if open_ else 0.05) * SR)
    t = ta(n)
    return filt(noise(n), "high", 7500) * np.exp(-t * (14 if open_ else 80)) * 0.32


def saw(freq, n, detune=0.0):
    t = ta(n)
    out = np.zeros(n)
    for d in ([0.0] if detune == 0 else [-detune, 0.0, detune]):
        ph = (freq * (1 + d) * t) % 1.0
        out += 2 * ph - 1
    return out / (1 if detune == 0 else 3)


CHORDS = [  # A minor: Am  F  C  G
    (55.00, [220.0, 261.63, 329.63]),
    (43.65, [174.61, 220.0, 261.63]),
    (65.41, [261.63, 329.63, 392.0]),
    (49.00, [196.0, 246.94, 293.66]),
]

music = np.zeros((2, N))
drums = np.zeros((2, N))
KD, CL, HC, HO = kick_drum(), clap(), hat(), hat(True)
nbeats = int(TOTAL / BEAT) + 2
for b in range(nbeats):
    t0 = b * BEAT
    place(drums, KD, t0, 1.0)
    if b % 4 in (1, 3):
        place(drums, CL, t0, 0.75)
    place(drums, HC, t0 + BEAT / 2, 0.8, pan=0.25)
    place(drums, HC, t0 + BEAT * 0.75, 0.35, pan=-0.25)
    if b % 8 == 7:
        place(drums, HO, t0 + BEAT / 2, 0.6, pan=0.2)

# sidechain pump shared by bass + pad
tt = ta(N)
pump = 1 - 0.75 * np.exp(-((tt % BEAT) / 0.09))
nbars = int(TOTAL / BAR) + 2
bass = np.zeros(N)
pad = np.zeros(N)
for bar in range(nbars):
    root, triad = CHORDS[bar % 4]
    i0 = int(bar * BAR * SR)
    n = int(BAR * SR)
    if i0 >= N:
        break
    n = min(n, N - i0)
    # bass: offbeat 8ths
    bl = np.zeros(n)
    for k in range(8):
        s = int((k * BEAT / 2) * SR)
        ln = int(BEAT / 2 * SR * 0.9)
        if s >= n:
            break
        ln = min(ln, n - s)
        te = ta(ln)
        note = saw(root * (2 if k % 2 else 1), ln) * np.exp(-te * 6)
        bl[s:s + ln] += note
    bass[i0:i0 + n] += bl
    chord = sum(saw(f, n, 0.004) for f in triad) / 3
    fade = np.minimum(1, np.minimum(ta(n) / 0.02, (n / SR - ta(n)) / 0.05))
    pad[i0:i0 + n] += chord * fade
bass = filt(bass, "low", 380, 3) * 0.55
pad = filt(pad, "low", 1600, 2) * 0.22
place(music, bass * pump, 0)
music[0] += pad * pump * 0.9
music[1] += pad * pump * 1.1
music += drums * 0.9

# arrangement: dips before each live goal, muffled during the replay, end fade
gain_pts = [(0, 1.0)]
for g in live_goals:
    gain_pts += [(g - 0.55, 1.0), (g - 0.35, 0.12), (g + 0.1, 0.12), (g + 0.14, 1.0)]
gain_pts += [(TOTAL - 0.45, 1.0), (TOTAL, 0.0), (TOTAL + 1, 0.0)]
gain_pts.sort()
mg = env_curve(gain_pts)
muffled = filt(music, "low", 520, 2)
rp0, rp1 = replay["start"], replay["start"] + replay["dur"]
mix_r = env_curve([(0, 0), (rp0 - 0.05, 0), (rp0 + 0.15, 1), (rp1 - 0.25, 1), (rp1 + 0.05, 0), (TOTAL + 1, 0)])
music = (music * (1 - mix_r) + muffled * mix_r * 0.8) * mg

# ------------------------------------------------------------------ crowd
ex_pts = [(0, 0.4)]
for s in segs:
    if s["type"] == "clip":
        ex_pts += [(s["start"] + 0.05, 0.35)]
for g, sh in zip(live_goals, shots):
    ex_pts += [(sh - 1.0, 0.38), (sh, 0.62), (g, 0.7), (g + 0.25, 1.0), (g + 1.2, 0.85), (g + 3.0, 0.5)]
ex_pts += [(rp0, 0.4), (slow_goals[0] if slow_goals else rp0 + 2, 0.45), ((slow_goals[0] + 0.5) if slow_goals else rp0 + 2.5, 0.75), (rp1, 0.55), (TOTAL, 0.5), (TOTAL + 1, 0.4)]
ex_pts.sort()
# keep the last value written for each time (later entries win on ties)
ex = env_curve(ex_pts)
base = np.stack([filt(noise(N), "band", [220, 2600]), filt(noise(N), "band", [220, 2600])])
base /= np.abs(base).max()
roar = np.stack([filt(noise(N), "band", [600, 4500]), filt(noise(N), "band", [600, 4500])])
roar /= np.abs(roar).max()
murmur = 1 + 0.35 * filt(noise(N), "low", 3)[None, :] / 0.05
murmur = np.clip(murmur, 0.5, 1.6)
crowd = base * (0.25 + 0.75 * ex) * murmur + roar * np.clip((ex - 0.55) / 0.45, 0, 1) ** 1.5 * 1.2
crowd_muf = filt(crowd, "low", 900)
crowd = crowd * (1 - mix_r) + crowd_muf * mix_r
crowd *= env_curve([(0, 0), (0.25, 1), (TOTAL - 0.4, 1), (TOTAL, 0), (TOTAL + 1, 0)])

# ------------------------------------------------------------------ sfx
sfx = np.zeros((2, N))


def strike(strength=1.0, slow=False):
    n = int((0.5 if slow else 0.2) * SR)
    t = ta(n)
    k = 0.55 if slow else 1.0
    f = (55 + 90 * np.exp(-t * 45 * k)) * k
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22 * k)
    clk = filt(noise(n), "band", [1200 * k, 5000 * k]) * np.exp(-t * 260 * k) * 0.6
    return (body + clk) * strength


def net_swish(slow=False):
    n = int((0.7 if slow else 0.4) * SR)
    t = ta(n)
    k = 0.6 if slow else 1.0
    nz = filt(noise(n), "band", [1800 * k, 7000 * k])
    env = (1 - np.exp(-t * 80)) * np.exp(-t * (6 if slow else 11))
    rattle = 1 + 0.4 * np.sin(2 * np.pi * 26 * t)
    return nz * env * rattle


def whistle():
    n = int(0.42 * SR)
    t = ta(n)
    trill = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 34 * t))
    tone = np.sin(2 * np.pi * 2950 * t) + 0.5 * np.sin(2 * np.pi * 3120 * t)
    env = np.minimum(1, t / 0.015) * np.minimum(1, (n / SR - t) / 0.04)
    return (tone * trill * 0.6 + filt(noise(n), "band", [2500, 4000]) * 0.25) * env


def whoosh(dur=0.45):
    n = int(dur * SR)
    t = ta(n)
    nz = noise(n)
    out = np.zeros(n)
    bands = [(250, 700), (500, 1400), (1000, 2800), (2000, 5500)]
    for j, (lo, hi) in enumerate(bands):
        c = (j + 0.5) / len(bands)
        w = np.exp(-((t / dur - c) ** 2) / 0.03)
        out += filt(nz, "band", [lo, hi]) * w
    return out * np.sin(np.pi * t / dur) ** 2


def impact(size=1.0):
    n = int(1.6 * SR)
    t = ta(n)
    boom = np.sin(2 * np.pi * np.cumsum(38 + 50 * np.exp(-t * 8)) / SR) * np.exp(-t * 2.6)
    crash = filt(noise(n), "high", 4500) * np.exp(-t * 2.2) * 0.35
    hit = filt(noise(n), "band", [200, 2500]) * np.exp(-t * 18) * 0.6
    return np.tanh((boom * 1.2 + crash + hit) * 1.3) * size


def riser(dur):
    n = int(dur * SR)
    t = ta(n)
    u = t / dur
    f = 180 + 700 * u ** 2
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    nz = noise(n)
    hi = filt(nz, "high", 1500) * u
    lo = filt(nz, "band", [400, 1500]) * (1 - u)
    return (tone + (hi + lo) * 0.5) * u ** 1.6


def heartbeat():
    n = int(0.5 * SR)
    t = ta(n)
    a = np.sin(2 * np.pi * 52 * t) * np.exp(-t * 18)
    b = np.zeros(n)
    i = int(0.16 * SR)
    b[i:] = np.sin(2 * np.pi * 48 * t[: n - i]) * np.exp(-t[: n - i] * 16) * 0.7
    return np.tanh((a + b) * 2.0)


for e in events:
    t, typ, slow = e["t"], e["type"], e.get("slow", False)
    if typ == "kick":
        place(sfx, strike(e.get("s", 1.0), slow), t, 0.75)
    elif typ == "touch":
        place(sfx, strike(0.25), t, 0.6, pan=-0.1)
    elif typ == "net":
        place(sfx, net_swish(slow), t, 0.5)
    elif typ == "whistle":
        place(sfx, whistle(), t, 0.22, pan=0.3)
    elif typ == "whoosh":
        place(sfx, whoosh(0.45), t - 0.22, 0.55)
    elif typ == "goal":
        if slow:
            place(sfx, impact(0.7), t + 0.08, 0.7)
        else:
            place(sfx, impact(1.0), t + 0.12, 0.85)
    elif typ == "hit":
        place(sfx, impact(1.0), t, 0.9)
    elif typ == "hit2":
        place(sfx, impact(0.5), t, 0.45)
    elif typ == "replay":
        w = whoosh(0.6)[::-1]
        place(sfx, w, t - 0.35, 0.6)
    elif typ == "outro":
        place(sfx, whoosh(0.5), t - 0.2, 0.45)

for g, sh in zip(live_goals, shots):
    d = max(0.8, g - sh + 0.9)
    place(sfx, riser(d), g - d, 0.35)
for k in range(5):
    place(sfx, heartbeat(), rp0 + 0.35 + k * 0.85, 0.55)

# ------------------------------------------------------------------ mix
mix = music * 0.42 + crowd * 0.32 + sfx * 0.8
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
mix /= np.abs(mix).max() / 0.89
mix = mix[:, : int(TOTAL * SR)]
wavfile.write(OUT, SR, (mix.T * 32767).astype(np.int16))
print(f"wrote {OUT}: {mix.shape[1] / SR:.2f}s, live goals at {[round(g, 2) for g in live_goals]}")
