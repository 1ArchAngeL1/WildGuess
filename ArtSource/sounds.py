"""Synthesises every sound effect, so there is nothing to license."""
import sys, wave, numpy as np
out = sys.argv[1]; SR = 44100; rs = np.random.RandomState(3); T = lambda s: np.arange(int(SR * s)) / SR
def lp(x, f):                                                   # one-pole low-pass; f may vary over time
    a = 1 - np.exp(-2 * np.pi * np.broadcast_to(f, x.shape) / SR); y = np.empty_like(x); s = 0.
    for i in range(len(x)): s += a[i] * (x[i] - s); y[i] = s
    return y
hp = lambda x, f: x - lp(x, f); nz = lambda s: rs.randn(int(SR * s)); env = lambda t, a, d: np.minimum(t / a, 1) * np.exp(-t / d)
def save(n, x, peak=.85): x = np.asarray(x); x = x / max(1e-6, np.abs(x).max()) * peak; x[-400:] *= np.linspace(1, 0, 400); w = wave.open(f'{out}/{n}.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
def gun(body, crack, tail, boom):
    s = 1.6; t = T(s); x = np.tanh(3 * lp(nz(s), 5200) * np.exp(-t / crack)) + 1.1 * np.sin(2 * np.pi * (boom * t + 60 * .05 * (1 - np.exp(-t / .05)))) * np.exp(-t / body) + .35 * lp(nz(s), 900 * np.exp(-t * 2) + 160) * np.exp(-t / tail) * 3
    for d, g in ((.13, .22), (.24, .15), (.41, .09)): k = int(d * SR); e = np.zeros_like(x); e[k:] = lp(x[:-k], 1300) * g; x = x + e
    return np.tanh(x * 1.4)
save('shot_rifle', gun(.10, .035, .45, 62)); save('shot_shotgun', gun(.16, .060, .50, 48)); save('shot_revolver', gun(.07, .028, .30, 85))
click = lambda f, d: np.sin(2 * np.pi * f * T(.06)) * np.exp(-T(.06) / d) + .5 * hp(nz(.06), 2500) * np.exp(-T(.06) / (d * .5))
def seq(L, parts):
    x = np.zeros(int(SR * L))
    for a, p, g in parts: i = int(a * SR); q = p[:len(x) - i]; x[i:i + len(q)] += q * g
    return x
save('dry', seq(.15, [(0, click(1900, .006), 1), (.05, click(1300, .008), .5)]), .5); save('reload', seq(1.5, [(.05, click(900, .015), .8), (.35, click(620, .02), .7), (.62, click(1500, .008), .6), (.95, click(700, .018), .9), (1.15, click(1100, .012), 1)]), .6); save('pickup', seq(.35, [(0, click(700, .02), .8), (.08, click(1050, .02), .9)]) + .0, .6); save('tick', click(1000, .012), .4)
note = lambda f, d, L=.9: (np.sin(2 * np.pi * f * T(L)) + .35 * np.sin(4 * np.pi * f * T(L)) * np.exp(-T(L) / .1) + .12 * np.sin(8 * np.pi * f * T(L)) * np.exp(-T(L) / .04)) * env(T(L), .004, d)
save('hit', seq(1.1, [(0, note(660, .16), .8), (.09, note(880, .2), .9), (.18, note(1320, .3), 1)]), .7); save('wrong', seq(.9, [(0, note(330, .13), 1), (.14, note(247, .22), 1)]), .6)
save('win', seq(2.6, [(i * .15, note(f, .35), 1) for i, f in enumerate((392, 494, 587, 784))] + [(.62, note(988, .7, 1.6), .9), (.62, note(784, .7, 1.6), .7)]), .7); save('lose', seq(2.4, [(i * .24, note(f, .4), 1) for i, f in enumerate((440, 392, 330))] + [(.74, note(262, .7, 1.5), 1)]), .6)
def rustle(L, n): t = T(L); x = np.zeros_like(t); [x.__iadd__(np.exp(-((t - c) / w) ** 2) * g) for c, w, g in zip(rs.rand(n) * L * .7 + .03, .012 + rs.rand(n) * .03, .4 + rs.rand(n))]; return hp(lp(nz(L), 7500), 1800) * x
save('rustle', rustle(.55, 9), .55); t = T(.4); save('leap', hp(lp(nz(.4), 700 + 2600 * np.sin(np.pi * t / .4) ** 2), 350) * np.sin(np.pi * t / .4) ** 2, .4); save('land', lp(nz(.25), 260) * np.exp(-T(.25) / .04) * 4 + .25 * rustle(.25, 4), .6); save('step', lp(nz(.2), 420) * np.exp(-T(.2) / .03) * 3 + .35 * rustle(.2, 4), .5)
def chirp(parts):
    o = []
    for f0, f1, d, gap, gr in parts: t = T(d); f = f0 + (f1 - f0) * (t / d) + 55 * np.sin(2 * np.pi * 27 * t); ph = 2 * np.pi * np.cumsum(f) / SR; v = np.sin(ph) + .55 * np.sin(2 * ph) + .32 * np.sin(3 * ph) + .15 * np.sin(4 * ph); v = v * (1 + gr * np.sin(2 * np.pi * 63 * t)) + .10 * hp(nz(d), 1800)[:len(t)]; o += [np.tanh(v) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .6, np.zeros(int(gap * SR))]
    return lp(np.concatenate(o), 5200)
save('chirp1', chirp([(620, 980, .09, .05, .1), (650, 1050, .09, .05, .1), (700, 1200, .12, .1, .1)]), .6); save('chirp2', chirp([(420, 560, .14, .06, .5), (450, 620, .16, .06, .5), (480, 760, .2, .1, .4)]), .6); save('chirp3', chirp([(900, 1300, .06, .03, 0), (1200, 800, .1, .08, .1), (900, 1400, .07, .1, 0)]), .55)
L = 24; t = T(L); wind = lp(hp(nz(L), 120), 420 + 160 * np.sin(2 * np.pi * t / L * 3)) * (.7 + .3 * np.sin(2 * np.pi * t / L * 2)); x = wind * .55 + hp(nz(L), 4500) * .010 * (1 + np.sin(2 * np.pi * t * 11)) * (.5 + .5 * np.sin(2 * np.pi * t / L * 4))       # wind + insects
for k in range(46):                                             # distant birds
    a = rs.rand() * (L - 1.4); f = 2100 + rs.rand() * 2300; g = .018 + .05 * rs.rand(); m = rs.randint(2, 7); sw = rs.randn() * 900
    for j in range(m): d = .05 + .05 * rs.rand(); q = T(d); i = int((a + j * (.09 + .05 * rs.rand())) * SR); s = np.sin(2 * np.pi * (f * q + sw * q * q / d)) * np.sin(np.pi * q / d) ** 2 * g * 3; x[i:i + len(s)] += s[:max(0, len(x) - i)]
n = SR; f = np.linspace(0, 1, n); x[:n] = x[:n] * f + x[-n:] * (1 - f); x = x[:-n]; x = x / np.abs(x).max() * .6; w = wave.open(f'{out}/forest.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()

# ---- night, coast and flashlight
def loop(n, x, peak):                                            # cross-fades the end into the start, so it repeats without a click
    k = SR; f = np.linspace(0, 1, k); x[:k] = x[:k] * f + x[-k:] * (1 - f); x = x[:-k]; x = x / np.abs(x).max() * peak; w = wave.open(f'{out}/{n}.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
def tone(f, amp, harm=(1,)): ph = 2 * np.pi * np.cumsum(f) / SR; return sum(g * np.sin((i + 1) * ph) for i, g in enumerate(harm)) * amp
L = 26; t = T(L); low = lp(lp(nz(L), 260), 260 + 120 * np.sin(2 * np.pi * t / L * 2)) * (.6 + .4 * np.sin(2 * np.pi * t / L * 3 + 1)); x = low * 2.2                               # hollow wind
for f, rate, g, ph in ((4150, 13, .050, 0), (4480, 15, .035, .6), (3820, 11, .030, 1.7)): gate = np.clip(np.sin(2 * np.pi * t * (.9 + ph * .12) + ph * 3) * 3, 0, 1); x += np.sin(2 * np.pi * f * t) * (np.sin(np.pi * t * rate * 2) ** 2) * gate * g * (.6 + .4 * np.sin(2 * np.pi * t / L * 2 + ph))     # crickets
for k in range(7):                                               # frogs by the pond
    a = rs.rand() * (L - 2); q = T(.32); s = np.sin(2 * np.pi * (190 + 40 * rs.rand()) * q) * (np.sin(2 * np.pi * 34 * q) > 0) * np.sin(np.pi * q / .32) * .10; i = int(a * SR); x[i:i + len(s)] += lp(s, 900)
drone = (np.sin(2 * np.pi * 55 * t) + .7 * np.sin(2 * np.pi * 58.2 * t)) * .045 * (.5 + .5 * np.sin(2 * np.pi * t / L * 2 - 1)); loop('night', x + drone, .6)          # two low notes that never quite agree
L = 25; t = T(L); swell = sum(np.clip(np.sin(2 * np.pi * (t / p + o)), 0, 1) ** 2.2 * g for p, o, g in ((25 / 3, 0, 1), (25 / 4, .3, .7), (5, .65, .5))); wash = lp(nz(L), 700 + 2600 * swell / swell.max()); loop('sea', wash * (.18 + swell) + lp(nz(L), 140) * .8, .6)
q = lambda d: T(d) / d; hoot = lambda f, d: tone(f * (1 + .05 * np.sin(np.pi * q(d)) - .03 * q(d)), 1, (1, .18, .06)) * np.sin(np.pi * q(d)) ** .7 + .03 * lp(nz(d), 900) * np.sin(np.pi * q(d))
def far(x, wet=.5):                                              # a cold echo, as if across a valley
    y = np.concatenate([x, np.zeros(int(1.6 * SR))]); e = lp(y, 1500); o = y * (1 - wet * .4)
    for d, g in ((.19, .40), (.31, .30), (.47, .22), (.71, .15), (1.02, .09)): k = int(d * SR); o[k:] += e[:-k] * g * wet * 1.6
    return o
save('owl', far(seq(2.3, [(0, hoot(392, .26), .8), (.42, hoot(392, .16), .6), (.72, hoot(385, .62), 1), (1.55, hoot(372, .70), .9)])), .6)
d = 3.4; u = q(d); f = 300 + 330 * (1 - np.exp(-u * 7)) - 130 * np.clip(u - .55, 0, 1) ** 1.3 * 2 + 9 * np.sin(2 * np.pi * 5.2 * T(d)) * np.clip(u * 3 - .6, 0, 1); save('howl', far(lp(tone(f, 1, (1, .5, .24, .10)), 2200) * np.minimum(u * 9, 1) * np.clip((1 - u) * 3.2, 0, 1), .75), .65)
snap = lambda g: np.tanh(4 * hp(nz(.09), 900) * np.exp(-T(.09) / .006)) * g; save('twig', seq(.7, [(0, snap(1), 1), (.035, snap(.6), .7), (.11, rustle(.45, 6), .55), (.21, snap(.35), .5)]), .6)
thump = lambda f, d: np.sin(2 * np.pi * (f * T(d) + 14 * .03 * (1 - np.exp(-T(d) / .03)))) * np.exp(-T(d) / (d * .28)); save('heart', seq(.62, [(0, thump(46, .28), 1), (.19, thump(58, .24), .72)]), .85)
save('click', seq(.12, [(0, click(2300, .004), 1), (.028, click(1500, .006), .6)]), .5); d = .5; save('splash', hp(lp(nz(d), 3200 * np.exp(-T(d) * 5) + 500), 260) * np.minimum(T(d) / .015, 1) * np.exp(-T(d) / .13), .5)
