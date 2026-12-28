"""Second set of synthesised sounds: gun handling, footsteps, monkey voices, pranks and island things. Usage: sounds_more.py <Audio folder>"""
import sys, wave, numpy as np
out = sys.argv[1]; SR = 44100; rs = np.random.RandomState(11); T = lambda s: np.arange(int(SR * s)) / SR; nz = lambda s: rs.randn(int(SR * s))
def lp(x, f):                                                   # one-pole low-pass; f may vary over time
    a = 1 - np.exp(-2 * np.pi * np.broadcast_to(f, x.shape) / SR); y = np.empty_like(x); s = 0.
    for i in range(len(x)): s += a[i] * (x[i] - s); y[i] = s
    return y
hp = lambda x, f: x - lp(x, f)
def res(x, f, bw):                                               # resonator: rings at f, which may glide
    f = np.broadcast_to(f, x.shape); r = np.exp(-np.pi * bw / SR); c = 2 * r * np.cos(2 * np.pi * f / SR); g = (1 - r * r) * .5; y = np.empty_like(x); a = b = 0.
    for i in range(len(x)): v = g * x[i] + c[i] * a - r * r * b; b = a; a = v; y[i] = v
    return y
def write(n, x, peak): x = x / max(1e-6, np.abs(x).max()) * peak; w = wave.open(f'{out}/{n}.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close(); print(n, round(len(x) / SR, 2))
def save(n, x, peak=.7): x = np.array(x, float); k = min(400, len(x) // 4); x[-k:] *= np.linspace(1, 0, k); write(n, x, peak)
def loop(n, x, peak, fade=.5): k = int(SR * fade); f = np.linspace(0, 1, k); x = np.array(x, float); x[:k] = x[:k] * f + x[-k:] * (1 - f); write(n, x[:-k], peak)
def seq(L, parts):
    x = np.zeros(int(SR * L))
    for a, p, g in parts: i = int(a * SR); q = p[:max(0, len(x) - i)]; x[i:i + len(q)] += q * g
    return x
def ping(fs, d, L=.25, g=None): t = T(L); return sum((1 if g is None else g[i]) * np.sin(2 * np.pi * f * t + i) * np.exp(-t / (d / (1 + i * .45))) for i, f in enumerate(fs))
def clack(f, d=.012, body=.5, L=.12): t = T(L); return ping((f, f * 1.51, f * 2.37, f * 3.9), d, L, (1, .6, .5, .3)) + body * lp(nz(L), 2600) * np.exp(-t / .006) * 3 + .35 * np.sin(2 * np.pi * 210 * t) * np.exp(-t / .018)
def swish(L, f0, f1, k=1.2): t = T(L) / L; return hp(lp(nz(L), f0 + (f1 - f0) * np.sin(np.pi * t)), 260) * np.sin(np.pi * t) ** k
def cloth(L): return hp(lp(nz(L), 2600), 500) * (np.abs(lp(nz(L), 26)) * 9 + .15) * np.sin(np.pi * T(L) / L) ** .8
def voice(f0, L, form, breath=.12, env=None):                    # a throat: pulses through three resonances
    t = T(L); f = np.interp(t / L, np.linspace(0, 1, len(f0)), f0); ph = np.cumsum(f) / SR; src = (2 * (ph % 1) - 1) + breath * nz(L); src = lp(src, 3400); e = np.sin(np.pi * np.clip(t / L, 0, 1)) ** .5 if env is None else env(t / L)
    return sum(res(src, np.interp(t / L, np.linspace(0, 1, len(np.atleast_1d(a))), np.atleast_1d(a)), b) * g for a, b, g in form) * e
AH = ((740, 90, 1), (1180, 110, .7), (2600, 170, .35)); UH = ((560, 90, 1), (1000, 110, .5), (2400, 170, .2)); OO = ((340, 80, 1), (820, 110, .5), (2300, 160, .15)); EE = ((360, 80, .8), (2150, 140, .8), (2900, 190, .5))

# ---- the hunter's body and boots
save('jump', seq(.42, [(0, voice((128, 150, 118), .17, UH, .3), 1), (.02, cloth(.34), .30), (.05, clack(1500, .01), .06)]), .55)
save('thud', seq(.5, [(0, lp(nz(.3), 240) * np.exp(-T(.3) / .045), 9), (.0, lp(nz(.12), 1300) * np.exp(-T(.12) / .012), 1.4), (.03, voice((118, 92), .16, UH, .4), .55), (.05, cloth(.3), .22), (.06, ping((2300, 3900, 5200), .02, .2), .05)]), .7)
save('gear', seq(.4, [(0, cloth(.3), .5), (.04, ping((2100, 3350, 4900), .022, .2), .10), (.13, ping((1850, 3100, 5300), .02, .2), .07), (.2, ping((2500, 4100, 6000), .016, .15), .05)]), .4)
br = lambda L, f: res(nz(L), f, 420) * np.sin(np.pi * T(L) / L) ** 1.4; save('breath', seq(1.5, [(0, br(.55, 1650), .8), (.68, br(.7, 1050), 1)]), .4)
save('pant', seq(.62, [(0, br(.26, 2700), .7), (.27, br(.32, 1750) + .5 * voice((330, 280), .32, UH, .8) * np.sin(np.pi * T(.32) / .32), 1)]), .38)          # a small animal out of breath
save('stepwood', seq(.26, [(0, np.sin(2 * np.pi * 165 * T(.2)) * np.exp(-T(.2) / .030) + .5 * np.sin(2 * np.pi * 312 * T(.2)) * np.exp(-T(.2) / .018), .9), (0, lp(nz(.2), 900) * np.exp(-T(.2) / .014), 2.2), (.07, lp(nz(.15), 700) * np.exp(-T(.15) / .02), .6)]), .55)
save('stepsand', hp(lp(nz(.26), 2400), 300) * np.sin(np.pi * np.clip(T(.26) / .26, 0, 1)) ** 1.3 * (.6 + .4 * np.abs(lp(nz(.26), 60)) * 8), .38)
save('stepstone', seq(.2, [(0, lp(nz(.15), 1900) * np.exp(-T(.15) / .009), 2), (0, np.sin(2 * np.pi * 240 * T(.15)) * np.exp(-T(.15) / .012), .6), (.03, hp(nz(.12), 2500) * np.exp(-T(.12) / .02), .12)]), .5)
save('draw', seq(.42, [(0, cloth(.26), .6), (.16, clack(1250, .012), .7), (.2, ping((2400, 3700), .03, .2), .12)]), .5); save('aim', seq(.22, [(0, cloth(.18), .5), (.06, clack(1900, .006, .3, .08), .22)]), .28)
save('slip', seq(1.25, [(0, swish(.22, 600, 5200), .8), (.04, np.sin(2 * np.pi * np.cumsum(np.interp(T(.55), (0, .10, .55), (520, 1250, 260))) / SR) * np.sin(np.pi * T(.55) / .55) ** .6, .32), (.30, voice((240, 300, 190), .34, AH, .25), .75), (.62, lp(nz(.4), 230) * np.exp(-T(.4) / .06), 9), (.64, cloth(.4), .35), (.70, ping((2100, 3350), .03, .2), .07)]), .7)
trill = lambda L: (lambda t: np.sin(2 * np.pi * np.cumsum(2850 + 170 * np.sign(np.sin(2 * np.pi * 34 * t))) / SR) * (.72 + .28 * np.sin(2 * np.pi * 34 * t)) + .10 * hp(nz(L), 2400))(T(L)) * np.minimum(T(L) / .02, 1) * np.minimum((L - T(L)) / .03, 1); save('whistle', seq(1.25, [(0, trill(.22), .8), (.34, trill(.72), 1)]), .55)
save('slurp', seq(1.3, [(0, res(nz(.55), np.linspace(700, 2300, len(T(.55))), 260) * np.sin(np.pi * T(.55) / .55) * (.6 + .4 * np.sin(2 * np.pi * 21 * T(.55))), 1), (.66, np.sin(2 * np.pi * np.cumsum(np.interp(T(.12), (0, .12), (300, 140))) / SR) * np.exp(-T(.12) / .04), .5), (.86, voice((150, 165, 120), .36, AH, .5), .6)]), .5)

# ---- gun handling
save('cock', seq(.2, [(0, clack(1700, .010), .7), (.055, clack(2300, .012), 1)]), .5); save('cylopen', seq(.34, [(0, clack(2100, .008), .7), (.09, swish(.12, 700, 2600), .35), (.17, clack(1150, .022), 1), (.17, ping((2700, 4300), .06, .16), .16)]), .55)
save('cylclose', seq(.36, [(0, swish(.08, 700, 2400), .3), (.07, clack(900, .02), 1), (.075, ping((1900, 3300, 5100), .05, .2), .2), (.16, clack(2500, .006), .3)]), .62); save('spin', seq(.6, [(i * .045 + i * i * .0018, clack(2600, .005, .3, .05), .7 * .9 ** i) for i in range(10)]), .35)
save('insert', seq(.22, [(0, ping((3100, 5200), .02, .12), .25), (.045, clack(1400, .010, .6), .9)]), .42); brass = lambda f: ping((f, f * 1.62, f * 2.31, f * 2.9), .055, .3, (1, .7, .5, .25))
save('casings', seq(1.1, [(a, brass(2900 + rs.rand() * 1300), g) for a, g in ((.10, .9), (.14, .8), (.17, 1), (.22, .7), (.27, .8), (.31, .6), (.40, .5), (.47, .45), (.55, .3), (.64, .25), (.74, .15))] + [(0, clack(1300, .012), .7)]), .5)
save('breakopen', seq(.5, [(0, clack(1600, .012), .8), (.06, res(nz(.2), 900, 200) * np.sin(np.pi * T(.2) / .2), .8), (.22, clack(560, .04, .9, .25), 1), (.23, ping((1500, 2600, 4100), .08, .25), .16)]), .6); save('breakclose', seq(.45, [(0, res(nz(.12), 1100, 220) * np.sin(np.pi * T(.12) / .12), .6), (.11, clack(480, .045, 1.1, .3), 1.1), (.112, clack(1500, .02), .8), (.12, ping((1700, 2900, 4700), .07, .28), .2)]), .7)
hull = lambda f: seq(.2, [(0, np.sin(2 * np.pi * f * T(.18)) * np.exp(-T(.18) / .016), 1), (0, lp(nz(.18), 1800) * np.exp(-T(.18) / .006), 1.5)]); save('hulls', seq(.95, [(0, swish(.14, 500, 1900), .4), (.36, hull(420), .9), (.45, hull(470), .8), (.55, hull(440), .5), (.62, hull(500), .4), (.72, hull(450), .25)]), .45); save('shellin', seq(.3, [(0, res(nz(.12), 1500, 300) * np.sin(np.pi * T(.12) / .12), .5), (.11, hull(330), 1), (.115, clack(1200, .014), .5)]), .5)

# ---- monkeys
def ape(parts, g=1.):
    o = []
    for f0, d, gap, form in parts: o += [voice(f0, d, form, .22, lambda u: np.minimum(u * 9, 1) * (1 - u) ** .6), np.zeros(int(gap * SR))]
    return np.concatenate(o) * g
up = lambda f: tuple((a if np.ndim(a) else a * f, b * f, c) for a, b, c in ((760, 90, 1), (1300, 120, .8), (2700, 180, .4))); oo = tuple((a * 1.25, b, c) for a, b, c in OO); ah = up(1.25); ee = tuple((a * 1.15, b, c) for a, b, c in EE)
save('laugh', ape([((330, 400), .13, .05, oo), ((340, 420), .12, .05, oo), ((430, 520), .10, .045, ah), ((450, 560), .095, .045, ah), ((470, 600), .095, .045, ah), ((470, 590), .09, .05, ah), ((600, 780), .10, .04, ee), ((620, 800), .10, .04, ee), ((560, 700), .10, .05, ah), ((480, 420), .20, .02, ah)]), .7)
save('laugh2', ape([((520, 680), .08, .04, ee), ((540, 700), .08, .04, ee), ((560, 740), .08, .04, ee), ((420, 500), .11, .05, ah), ((400, 480), .11, .05, ah), ((390, 460), .12, .05, ah), ((360, 330), .22, .02, oo)]), .65)
drum = lambda f: np.sin(2 * np.pi * (f * T(.16) + 1.2 * (1 - np.exp(-T(.16) / .02)))) * np.exp(-T(.16) / .03) + .3 * lp(nz(.16), 700) * np.exp(-T(.16) / .01); save('chest', seq(1.5, [(i * .115, drum(118 + 14 * (i % 2)), .9) for i in range(9)] + [(.15, ape([((300, 430), .3, .05, oo), ((320, 520, 460), .45, .05, ah)]), .8)]), .7)
save('munch', seq(.95, [(a, res(nz(.11), f, 700) * np.exp(-T(.11) / .035), 1) for a, f in ((0, 900), (.06, 1500), (.30, 800), (.35, 1300), (.62, 850), (.67, 1100))]), .35); save('throwit', swish(.3, 500, 3600, 1.6), .4); save('whoosh', swish(.5, 260, 1500, 1.3), .35)
save('splat', seq(.6, [(0, lp(nz(.3), np.linspace(3600, 400, len(T(.3)))) * np.exp(-T(.3) / .05), 2.4), (.01, np.sin(2 * np.pi * np.cumsum(np.interp(T(.12), (0, .12), (260, 90))) / SR) * np.exp(-T(.12) / .05), 1), (.10, res(nz(.35), np.linspace(700, 1900, len(T(.35))), 180) * np.exp(-T(.35) / .1), .9), (.27, res(nz(.2), np.linspace(1500, 600, len(T(.2))), 200) * np.exp(-T(.2) / .06), .5)]), .7)
save('snore', seq(1.8, [(0, res(np.sign(np.sin(2 * np.pi * 33 * T(.8))) * .5 + nz(.8) * .3, 420, 160) * np.sin(np.pi * T(.8) / .8), 1), (1.0, br(.7, 900), .5)]), .35)

# ---- island things
t = T(.75); save('boing', np.sin(2 * np.pi * np.cumsum(150 + 210 * np.exp(-t * 5) + 95 * np.exp(-t * 4) * np.sin(2 * np.pi * 13 * t)) / SR) * np.exp(-t / .22) + .3 * np.sin(2 * np.pi * np.cumsum(420 + 260 * np.exp(-t * 4) * np.sin(2 * np.pi * 13 * t)) / SR) * np.exp(-t / .12), .6)
t = T(4.2); f0 = 92; save('gong', sum(g * np.sin(2 * np.pi * f0 * r * t * (1 + .0012 * np.sin(2 * np.pi * (.7 + i * .3) * t)) + i) * np.exp(-t / d) for i, (r, g, d) in enumerate(((1, 1, 1.6), (1.52, .6, 1.3), (2.02, .7, 1.1), (2.71, .5, .9), (3.36, .4, .7), (4.42, .35, .5), (5.9, .25, .35), (7.7, .18, .22)))) * np.minimum(t / .012, 1) + .4 * lp(nz(4.2), 700) * np.exp(-t / .03), .75)
save('drawer', seq(.6, [(0, res(nz(.4), 620, 260) * np.sin(np.pi * T(.4) / .4) ** .7 * (.6 + .4 * np.sign(np.sin(2 * np.pi * 47 * T(.4) + 3 * np.sin(9 * T(.4))))), 1), (.39, lp(nz(.2), 500) * np.exp(-T(.2) / .02), 3), (.40, clack(700, .014), .35)]), .5)
def creak(L, a, b): t = T(L); f = np.interp(t / L, (0, .4, 1), (a, b, a * .8)) * (1 + .12 * np.sin(2 * np.pi * 3.1 * t)); p = np.cumsum(f) / SR; k = np.diff(np.floor(p), prepend=0) > 0; x = k * (.6 + .4 * rs.rand(len(t))) * 6.; return (res(x, 760, 70) + .7 * res(x, 1420, 90) + .4 * res(x, 2350, 130)) * np.sin(np.pi * t / L) ** .6
save('chestopen', seq(1.0, [(0, clack(1100, .02), .5), (.06, creak(.62, 34, 92), 1), (.68, lp(nz(.25), 380) * np.exp(-T(.25) / .03), 2.2)]), .55); save('clink', seq(.4, [(0, ping((1900, 3150, 4700), .06, .3), .8), (.07, ping((2300, 3700), .04, .2), .4)]), .4); save('bump', seq(.35, [(0, np.sin(2 * np.pi * (170 * T(.3) + 2 * (1 - np.exp(-T(.3) / .04)))) * np.exp(-T(.3) / .06), 1), (0, lp(nz(.3), 1100) * np.exp(-T(.3) / .008), 1)]), .5)
t = T(3.5); loop('zip', res(nz(3.5), 1150 + 60 * np.sin(2 * np.pi * 1.2 * t), 160) * 1.4 + .20 * np.sin(2 * np.pi * np.cumsum(610 + 12 * np.sin(2 * np.pi * 2.4 * t)) / SR) * (.7 + .3 * np.sin(2 * np.pi * 26 * t)) + .3 * lp(nz(3.5), 500), .5)

# ---- the radio: a little island tune on plucked strings
def pluck(f, L, bright=.5, seed=0):
    n = int(SR / f); b = np.random.RandomState(seed).rand(n) * 2 - 1; b = lp(b, 1800 + 5200 * bright); o = np.empty(int(SR * L)); k = 0; last = 0.
    for i in range(len(o)): v = b[k]; o[i] = v; b[k] = (.5 * v + .5 * last) * .9965; last = v; k = (k + 1) % n
    return o
bpm = 112; q = 60 / bpm; N = lambda m: 440 * 2 ** ((m - 69) / 12); bars = 16; L = bars * 4 * q; song = np.zeros(int(SR * (L + 1.5)))
def put(at, x, g): i = int(at * SR); e = min(len(song), i + len(x)); song[i:e] += x[:e - i] * g
chords = [(60, 64, 67, 72), (57, 60, 64, 69), (65, 69, 72, 77), (67, 71, 74, 79)]; cache = {}
def P(m, L, br): return cache.setdefault((m, L, br), pluck(N(m), L, br, m))
tune = [(0, 76, 1), (1, 79, .5), (1.5, 76, .5), (2, 74, 1), (3, 72, 1), (4, 69, 1.5), (5.5, 72, .5), (6, 76, 2), (8, 77, 1), (9, 76, .5), (9.5, 74, .5), (10, 72, 1), (11, 69, 1), (12, 71, 1.5), (13.5, 74, .5), (14, 79, 2)]; tune2 = [(0, 79, .5), (.5, 79, .5), (1, 76, .5), (1.5, 79, 1), (2.5, 81, .5), (3, 79, 1), (4, 76, .5), (4.5, 72, .5), (5, 76, 1), (6, 81, 2), (8, 84, .5), (8.5, 81, .5), (9, 77, 1), (10, 81, .5), (10.5, 77, .5), (11, 74, 1), (12, 79, .5), (12.5, 78, .5), (13, 79, .5), (13.5, 83, .5), (14, 84, 2)]
for b in range(bars):
    c = chords[b % 4]
    for beat, up_, g in ((0, 0, .8), (1, 0, .55), (1.5, 1, .5), (2.5, 1, .55), (3, 0, .6), (3.5, 1, .45)):
        for j, m in enumerate(c[::-1] if up_ else c): put((b * 4 + beat + (.12 if beat % 1 else 0) * .5) * q + j * .011, P(m, .7, .7), g * .32)
    for beat, m in ((0, c[0] - 24), (2, c[2] - 24), (3, c[0] - 12)): put((b * 4 + beat) * q, P(m, .8, .15), 1.0)
    for e in range(8): put((b * 4 + e * .5 + (.06 if e % 2 else 0)) * q, hp(nz(.05), 5000) * np.exp(-T(.05) / .012), .10 if e % 2 else .05)
    put((b * 4 + 1) * q, lp(hp(nz(.09), 900), 4000) * np.exp(-T(.09) / .02), .30); put((b * 4 + 3) * q, lp(hp(nz(.09), 900), 4000) * np.exp(-T(.09) / .02), .34)
for r in range(4):
    for at, m, d in (tune if r % 2 == 0 else tune2): put((r * 16 + at) * q, P(m, min(1.2, d * q + .3), .9), .85)
k = int(SR * 1.5); song[:k] += song[-k:]; song = song[:-k]; write('radio', np.tanh(lp(hp(song, 240), 4600) * .9), .55)
print('SOUNDS DONE')

# ---- parrots, added last so everything above keeps its random numbers
def sq(f0, f1, d): t = T(d); f = np.interp(t / d, (0, .3, 1), (f0, f1, f0 * .8)) * (1 + .05 * np.sin(2 * np.pi * 61 * t)); x = 2 * (np.cumsum(f) / SR % 1) - 1 + .5 * nz(d); return (res(x, 2100, 380) + .8 * res(x, 3300, 480)) * np.sin(np.pi * t / d) ** .5
save('squawk', seq(1.3, [(0, sq(760, 1180, .20), 1), (.22, sq(820, 1250, .16), .9), (.45, sq(700, 1090, .26), 1)] + [(.1 + i * .085, hp(lp(nz(.07), 1500), 250) * np.sin(np.pi * T(.07) / .07), .55 * .93 ** i) for i in range(13)]), .6)
