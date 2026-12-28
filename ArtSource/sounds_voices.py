"""Voices: hunters who get something in the face, monkeys who find that funny, and what monkeys do in between.
The screams are real recordings (third_party/README.md); "ffuuu" and "ha ha ha" are the same voices, pushed through other vowels. Usage: sounds_voices.py <Audio folder>"""
import sys, os, wave, numpy as np
out = sys.argv[1]; SR = 44100; rs = np.random.RandomState(5); T = lambda s: np.arange(int(SR * s)) / SR; nz = lambda s: rs.randn(int(SR * s))
raw = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'third_party', 'voices', 'voices.npz')); V = {k: raw[k] / 32768. for k in raw.files}
def lp(x, f): a = 1 - np.exp(-2 * np.pi * np.broadcast_to(f, x.shape) / SR); y = np.empty_like(x); s = 0.; [y.__setitem__(i, s := s + a[i] * (x[i] - s)) for i in range(len(x))]; return y
hp = lambda x, f: x - lp(x, f)
def res(x, f, bw):
    f = np.broadcast_to(f, x.shape); r = np.exp(-np.pi * bw / SR); c = 2 * r * np.cos(2 * np.pi * f / SR); g = (1 - r * r) * .5; y = np.empty_like(x); a = b = 0.
    for i in range(len(x)): v = g * x[i] + c[i] * a - r * r * b; b = a; a = v; y[i] = v
    return y
def write(n, x, peak): x = np.array(x, float); k = min(900, len(x) // 5); x[-k:] *= np.linspace(1, 0, k); x = x / max(1e-6, np.abs(x).max()) * peak; w = wave.open(f'{out}/{n}.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close(); print(n, round(len(x) / SR, 2))
def seq(L, parts):
    x = np.zeros(int(SR * L))
    for a, p, g in parts: i = int(a * SR); q = p[:max(0, len(x) - i)]; x[i:i + len(q)] += q * g
    return x
env = lambda x, n=882: np.convolve(x ** 2, np.ones(n) / n, 'same') ** .5
def fade(x, a=.01, b=.05): x = x.copy(); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j) ** 1.3; return x
def even(x): return x / np.maximum(env(x, 1500), .06)                        # the same loudness all along
def pitch(x):
    """The voice's pitch now and then, smoothed, so it can be bent to a tune."""
    n = 1764; at, f = [], []
    for i in range(0, len(x) - n, 441):
        w = x[i:i + n] * np.hanning(n); c = np.fft.irfft(abs(np.fft.rfft(w, 2 * n)) ** 2)[:n]; lo, hi = SR // 650, SR // 130; k = lo + c[lo:hi].argmax()
        if c[k] > .45 * c[0]: at.append(i + n // 2); f.append(SR / k)
    f = np.array(f); m = np.median(f); f = np.clip(f, m * .72, m * 1.4); return np.interp(np.arange(len(x)), at, np.convolve(np.pad(f, 3, 'edge'), np.ones(7) / 7, 'valid'))
def throat(x):
    """What the vocal cords do, without the mouth: the recording with its own resonances taken out."""
    n, h, p = 1024, 256, 40; y = np.zeros(len(x)); w = np.hanning(n); norm = np.zeros(len(x)) + 1e-6
    for i in range(0, len(x) - n, h):
        s = x[i:i + n] * w; r = np.fft.irfft(abs(np.fft.rfft(s, 2 * n)) ** 2)[:p + 1]; r[0] *= 1.0005; r[0] += 1e-9; a = np.zeros(p + 1); a[0] = 1; e = r[0]
        for k in range(1, p + 1): q = -(a[:k] @ r[k:0:-1]) / e; b = a.copy(); b[1:k + 1] += q * a[k - 1::-1][:k]; a = b; e *= 1 - q * q
        y[i:i + n] += np.convolve(s, a)[:n] * w; norm[i:i + n] += w * w
    return y / norm
def sing(name, tune, L, mouth, breath=.05, start=.12):
    """One recording's vocal cords following a tune (Hz over the length), through another mouth."""
    x = V[name]; src = SRC.setdefault(name, (even(throat(x)), pitch(x))); s, f = src; n = int(L * SR); want = np.interp(np.arange(n) / n, np.linspace(0, 1, len(tune)), tune); lo, hi = int(start * SR), int(len(s) * .86); o = np.empty(n); at = float(lo); step = 1
    for i in range(n):                                                          # walks to and fro through the steady part
        k = int(at); o[i] = s[k] + (s[k + 1] - s[k]) * (at - k); at += step * want[i] / f[k]
        if at >= hi - 2 or at <= lo + 1: step = -step; at = min(max(at, lo + 2), hi - 3)
    o = o / np.abs(o).mean() * .3 + breath * nz(L)[:n]; t = np.linspace(0, 1, n); return sum(res(o, np.interp(t, np.linspace(0, 1, len(np.atleast_1d(a))), np.atleast_1d(a)), b) * g for a, b, g in mouth)
SRC = {}; UU = (((420, 350, 330), 80, 1), ((1100, 850, 760), 110, .55), ((2350,), 170, .22), ((3300,), 220, .10)); AA = ((820, 100, 1), (1280, 120, .8), (2700, 170, .4), (3700, 240, .2)); HA = ((880, 120, 1), (1650, 150, .9), (3000, 200, .5), (4200, 260, .25)); HO = ((560, 110, 1), (1100, 140, .6), (2900, 200, .25)); HI = ((470, 100, .8), (2500, 170, .9), (3500, 220, .6))
norm = lambda x: x / np.abs(x).max()
def eff(L=.20): t = T(L) / L; return (hp(nz(L), 3800) * .5 + hp(lp(nz(L), 9000), 1500) * .35) * np.sin(np.pi * np.minimum(t * 1.15, 1)) ** .7
def curse(yell, rate, cut, name, tune, L, gap=.02, fl=.20):
    """AAAAAHHH ... ffuuuuu"""
    x = V[yell]; x = np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x); x = norm(fade(x[:int(cut * SR)], .005, .10)); u = norm(sing(name, tune, L, UU)); t = T(L)[:len(u)] / L; u = u * np.minimum(t * 14, 1) * (1 - t) ** .75 * (1 + .10 * np.sin(2 * np.pi * 6.2 * T(L)[:len(u)])); a = len(x) / SR + gap; return seq(a + fl + L, [(0, x, 1), (a, norm(eff(fl)), .22), (a + fl * .72, u, .85)])
write('scream1', curse('y_3yell9', 1.0, 1.35, 'y_3yell14', (330, 350, 300, 230, 170), 1.05), .85)
write('scream2', curse('y_yell10', .97, 1.25, 'y_yell4', (300, 330, 270, 200, 150), 1.20), .85)
write('scream3', curse('y_3yell1', 1.04, 1.30, 'y_3yell2', (380, 400, 330, 260, 240, 180), 1.00), .85)
write('yelp1', fade(V['y_yell4'][:int(.95 * SR)]), .8); write('yelp2', fade(V['y_3yell5'][:int(.7 * SR)]), .8)

def ha(f0, f1, L, mouth, who, h=.05): t = T(L); v = norm(sing(who, (f0, f1), L, mouth, .10))[:len(t)]; e = np.minimum(t / .012, 1) * np.exp(-t / (L * .55)); b = hp(lp(nz(h + .03), 5200), 700); b *= np.sin(np.pi * np.linspace(0, 1, len(b))); return seq(h + L, [(0, norm(b), .15), (h * .8, v * e, 1)])
def laugh(notes, who):
    o, at = [], 0.
    for f, L, m, gap in notes: p = ha(f, f * .84, L, m, who); o.append((at, p, 1 if m is not HI else .8)); at += len(p) / SR + gap
    return seq(at + .15, o)
write('hahaha1', laugh([(560, .11, HO, .02), (600, .11, HO, .02)] + [(720 - i * 26, .115, HA, .018 + i * .003) for i in range(8)] + [(820, .30, HI, 0)], 'y_3yell14'), .8)
write('hahaha2', laugh([(640 + 60 * (i % 2) - i * 14, .10, HA, .02) for i in range(6)] + [(500, .13, HO, .03), (470, .13, HO, .03), (860, .12, HI, .02), (900, .12, HI, .02), (930, .26, HI, 0)], 'y_3yell5'), .8)
write('hahaha3', laugh([(900, .09, HI, .015), (930, .09, HI, .015), (960, .09, HI, .015)] + [(700 - i * 34, .125, HA, .022) for i in range(7)], 'y_2yell8'), .8)
def bubble(L, f0, f1, rough): t = T(L); f = np.interp(t / L, (0, .3, 1), (f0, f1, f0 * .7)) * (1 + rough * lp(nz(L), 30) * 5); ph = np.cumsum(f) / SR; p = np.maximum(0, np.sin(2 * np.pi * ph)) ** 6; return res(p + .15 * nz(L) * p, 240, 90) + .5 * res(p, 620, 140)
t = T(.62); parp = norm(bubble(.62, 74, 118, .5)) * np.sin(np.pi * np.minimum(t / .62 * 1.05, 1)) ** .5; sq = norm(sum(np.sin(2 * np.pi * np.cumsum(np.interp(T(.20), (0, .08, .2), (260, 420, 190))) / SR * k) / k for k in (1, 2, 3))) * np.sin(np.pi * T(.20) / .20)
write('poop', seq(1.05, [(0, parp, .8), (.58, sq, .22), (.80, norm(lp(nz(.12), 700)) * np.exp(-T(.12) / .02), .7), (.82, norm(res(nz(.16), np.linspace(900, 300, len(T(.16))), 160)) * np.exp(-T(.16) / .03), .5)]), .7)
def slop(L): return norm(res(nz(L), np.linspace(1500, 380, len(T(L))), 260) + .8 * res(nz(L), np.linspace(520, 200, len(T(L))), 120)) * np.exp(-T(L) / .06)
write('squelch', seq(.75, [(0, norm(lp(nz(.2), 420)) * np.exp(-T(.2) / .025), 1), (.0, slop(.3), .8), (.10, slop(.25), .45), (.22, slop(.22), .3), (.36, slop(.2), .16)]), .85)
def bzz(L, f): t = T(L); f = f * (1 + .05 * np.sin(2 * np.pi * 1.3 * t) + .05 * lp(nz(L), 5) * 9); ph = np.cumsum(f) / SR; return res(2 * (ph % 1) - 1, 620, 380) * (.45 + .55 * np.sin(2 * np.pi * (.7 * t + .3 * np.sin(2.1 * t))) ** 2)
x = bzz(3.4, 182) + .7 * bzz(3.4, 214) + .5 * bzz(3.4, 241); k = int(.4 * SR); f = np.linspace(0, 1, k); x[:k] = x[:k] * f + x[-k:] * (1 - f); x = x[:-k]; w = wave.open(f'{out}/flies.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x / abs(x).max() * .5 * 32767).astype('<i2').tobytes()); w.close(); print('flies', round(len(x) / SR, 2))
for i in (1, 2, 3): write(f'ape{i}', fade(V[f'monkey{i}']), .7)
