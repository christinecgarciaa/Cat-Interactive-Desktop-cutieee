"""Synthesises every sound effect from scratch (no recordings, nothing to license).
    python tools/make_sounds.py"""
import os, wave
import numpy as np
from scipy.signal import butter, lfilter

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'assets', 'sounds')
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(SR * d)) / SR


def band(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x)


def env(n, a, r, p=1.5):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na); e[-nr:] = np.linspace(1, 0, nr) ** p; return e


def voice(d, pitch, formants, breath=.02):
    """Glottal-ish harmonics through moving formants. pitch/formants are (time 0..1, value) curves."""
    t = T(d); u = t / d
    f0 = np.interp(u, *zip(*pitch)) * (1 + .012 * np.sin(2 * np.pi * 6 * t))
    ph = 2 * np.pi * np.cumsum(f0) / SR; x = np.zeros_like(t)
    for k in range(1, 16):
        f = f0 * k; g = sum(a * np.exp(-((f - np.interp(u, *zip(*c))) / w) ** 2) for c, w, a in formants)
        x += (g + .05 / k) * np.sin(k * ph) * (f < SR * .45)
    return x + breath * band(rng.standard_normal(len(t)), 1500, 6000)


def save(name, x, peak):
    x = x / np.abs(x).max() * peak
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())


os.makedirs(OUT, exist_ok=True)
x = voice(.62, [(0, 520), (.25, 760), (.6, 690), (1, 430)], [([(0, 700), (.35, 1500), (1, 800)], 420, 1), ([(0, 2300), (.4, 2700), (1, 1900)], 500, .5)])
save('meow', x * env(len(x), .05, .3), .5)
x = np.concatenate([voice(.13, [(0, 560), (1, 820)], [([(0, 1200), (1, 1700)], 500, 1)]) * env(int(SR * .13), .02, .06),
                    voice(.2, [(0, 700), (.6, 1050), (1, 980)], [([(0, 1500), (1, 2100)], 600, 1)]) * env(int(SR * .2), .02, .12)])
x *= 1 + .5 * np.sign(np.sin(2 * np.pi * 27 * np.arange(len(x)) / SR)) * .5   # rolled "prrrt"
save('happy', x, .45)
# purr: 25 Hz pulse train of low rumble, inhale/exhale, seamless 2.4 s loop
t = T(2.4); pulse = np.clip(np.sin(2 * np.pi * 25 * t), 0, 1) ** 3
n = band(np.tile(rng.standard_normal(len(t)), 2), 60, 420)[len(t):]
x = n * pulse * (.72 + .28 * np.cos(2 * np.pi * t / 1.2)) + .25 * np.sin(2 * np.pi * 50 * t) * pulse
save('purr', x, .42)
# snore: slow filtered-noise breath, flutter on the inhale, silence between
t = T(2.6); inh = np.clip(np.sin(np.pi * t / 1.1), 0, 1) * (t < 1.1); exh = np.clip(np.sin(np.pi * (t - 1.35) / .95), 0, 1) * ((t > 1.35) & (t < 2.3))
n = rng.standard_normal(len(t))
save('snore', band(n, 120, 520) * inh * (.6 + .4 * np.sin(2 * np.pi * 31 * t)) + .35 * band(n, 500, 1500) * exh, .3)
t = T(.07); save('footstep', band(rng.standard_normal(len(t)), 120, 700) * np.exp(-t * 70) + .6 * np.sin(2 * np.pi * 110 * t) * np.exp(-t * 60), .22)
t = T(.06); save('click', (np.sin(2 * np.pi * 880 * t) + .4 * np.sin(2 * np.pi * 1320 * t)) * np.exp(-t * 75) * env(len(t), .002, .02), .3)
print(sorted(os.listdir(OUT)))
