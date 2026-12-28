"""Third set of synthesised sounds: magazines and bolts, trackers, the laboratory alarm, prying, swimming. Usage: sounds_night.py <Audio folder>"""
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sounds_more.py')).read().split('# ---- the hunter')[0])     # the helpers
brass = lambda f: ping((f, f * 1.62, f * 2.31, f * 2.9), .055, .3, (1, .7, .5, .25)); slide = lambda L, f, g=1: res(nz(L), f, 260) * np.sin(np.pi * T(L) / L) * g

# ---- guns fed from a magazine
save('magout', seq(.42, [(0, clack(2300, .007, .4), .6), (.05, slide(.16, 1500), .8), (.19, clack(980, .016, .6), .5), (.20, cloth(.2), .18)]), .45)
save('magin', seq(.42, [(0, clack(1500, .008, .4), .35), (.04, slide(.10, 1250), .7), (.14, clack(720, .026, 1), 1), (.143, ping((1650, 2900, 4300), .035, .2), .18)]), .6)
save('rack', seq(.42, [(0, clack(1700, .008), .5), (.03, slide(.10, 1900), .9), (.12, clack(1250, .014), .7), (.20, slide(.05, 2300), .6), (.24, clack(860, .02, 1), 1), (.243, ping((2100, 3600, 5200), .04, .15), .22)]), .6)
save('boltopen', seq(.42, [(0, clack(1900, .009), .8), (.10, slide(.15, 1350), 1), (.25, clack(1050, .018, .8), .9), (.25, ping((1900, 3300), .05, .15), .2)]), .5)
save('boltclose', seq(.42, [(0, slide(.15, 1600), .9), (.15, clack(820, .022, 1), 1), (.25, clack(2100, .010), .8), (.25, ping((2500, 4100), .03, .15), .15)]), .55)
save('casing', seq(.5, [(0, brass(3700), .9), (.11, brass(3500), .55), (.19, brass(3900), .35), (.25, brass(3600), .2)]), .3)

# ---- trackers
tone = lambda f, L, d=.006: np.sin(2 * np.pi * f * T(L)) * np.minimum(T(L) / d, 1) * np.minimum((L - T(L)) / d, 1); sq = lambda f, L: lp(np.sign(np.sin(2 * np.pi * f * T(L))), 3600) * np.minimum(T(L) / .004, 1) * np.minimum((L - T(L)) / .01, 1)
save('beep', seq(.22, [(0, tone(1760, .07) + .25 * sq(1760, .07), 1), (.10, tone(2349, .08) + .25 * sq(2349, .08), .9)]), .28); save('blip', seq(.10, [(0, tone(1568, .05) + .2 * sq(1568, .05), 1)]), .2)
save('nosignal', seq(.5, [(0, sq(311, .13), 1), (.2, sq(247, .2), 1), (0, hp(nz(.45), 2500) * .25 * (np.abs(lp(nz(.45), 40)) * 6), .5)]), .28); save('trackeron', seq(.7, [(0, clack(2600, .005, .3, .05), .6), (.09, tone(880, .09), .5), (.19, tone(1319, .09), .5), (.29, tone(1760, .16), .6), (.05, hp(nz(.5), 3000) * np.exp(-T(.5) / .16), .12)]), .3)

# ---- the laboratory
t = T(4.0); f = 420 + 260 * (np.sin(2 * np.pi * .5 * t - np.pi / 2) * .5 + .5) ** .8; h = np.sin(2 * np.pi * np.cumsum(f) / SR); horn = np.tanh(2.6 * h) + .35 * np.tanh(2 * np.sin(4 * np.pi * np.cumsum(f) / SR + .4)); loop('alarm', lp(horn, 2400) + .25 * res(horn, 1500, 300), .5, .04)
t = T(1.4); save('zap', hp(nz(1.4), 1800) * (rs.rand(len(t)) < .02 + .3 * (np.abs(lp(nz(1.4), 14)) * 14 > .7)) * np.exp(-t / .5) + .4 * np.sign(np.sin(2 * np.pi * 100 * t)) * (np.abs(lp(nz(1.4), 14)) * 14 > .7) * np.exp(-t / .5), .3)
save('glass', seq(1.3, [(0, hp(nz(.12), 2600) * np.exp(-T(.12) / .02), 1.2)] + [(rs.rand() ** 1.8 * .8, ping((2500 + rs.rand() * 4200, 4100 + rs.rand() * 5000), .05, .22), .8 * rs.rand()) for _ in range(34)]), .5)

# ---- long crates: a nail gives, wood complains
def creak(L, a, b): t = T(L); f = np.interp(t / L, (0, .4, 1), (a, b, a * .8)) * (1 + .12 * np.sin(2 * np.pi * 3.1 * t)); p = np.cumsum(f) / SR; k = np.diff(np.floor(p), prepend=0) > 0; x = k * (.6 + .4 * rs.rand(len(t))) * 6.; return (res(x, 620, 70) + .7 * res(x, 1180, 90) + .4 * res(x, 2050, 130)) * np.sin(np.pi * t / L) ** .6
save('pry', seq(.8, [(0, creak(.6, 26, 74), 1), (.50, clack(640, .03, 1.2, .2), .9), (.52, ping((1700, 2650, 4100), .05, .2), .2)]), .6); save('crateopen', seq(1.2, [(0, creak(.42, 40, 110), .9), (.36, clack(420, .05, 1.5, .3), 1.3), (.38, lp(nz(.3), 900) * np.exp(-T(.3) / .04), 2), (.62, clack(520, .04, 1, .25), .6), (.80, clack(460, .035, 1, .25), .35)]), .7)
save('clatter', seq(1.0, [(0, clack(560, .05, 1.2, .3), 1), (.01, ping((1300, 2200, 3700, 5200), .10, .4), .4), (.17, clack(760, .03, 1, .2), .6), (.18, ping((1500, 2700, 4300), .07, .3), .25), (.31, clack(620, .03, 1, .2), .35), (.42, clack(840, .02, .8, .2), .2)]), .65)

# ---- water and climbing
bub = lambda L, n, lo, hi: seq(L, [(rs.rand() * (L - .12), np.sin(2 * np.pi * np.cumsum(np.interp(T(.09), (0, .09), (f0, f0 * 1.8))) / SR) * np.exp(-T(.09) / .025), .3 + .5 * rs.rand()) for f0 in lo + rs.rand(n) * (hi - lo)])
wash = lambda L, f0, f1, k: lp(nz(L), np.interp(T(L) / L, (0, .25, 1), (f0, f1, f0 * .5))) * np.sin(np.pi * T(L) / L) ** k * 3
save('stroke', seq(.95, [(0, wash(.8, 500, 1500, 1.5), 1), (.12, bub(.7, 14, 380, 1100), .35), (.45, hp(wash(.45, 1200, 3800, 1), 900), .3)]), .42); save('wade', seq(.55, [(0, wash(.42, 700, 2300, .8), 1), (.05, bub(.4, 9, 500, 1500), .4)]), .4)
save('bigsplash', seq(1.7, [(0, lp(nz(.5), 420) * np.exp(-T(.5) / .06), 8), (.02, hp(lp(nz(1.3), np.linspace(5200, 900, len(T(1.3)))), 300) * np.exp(-T(1.3) / .28), 1.5), (.18, bub(1.3, 34, 260, 1300), .55)]), .75); save('plip', seq(.4, [(0, np.sin(2 * np.pi * np.cumsum(np.interp(T(.14), (0, .14), (420, 1300))) / SR) * np.exp(-T(.14) / .035), 1), (0, hp(nz(.2), 1500) * np.exp(-T(.2) / .03), .5), (.08, bub(.3, 5, 600, 1500), .5)]), .45)
save('vault', seq(.7, [(0, cloth(.3), .5), (.06, lp(nz(.15), 800) * np.exp(-T(.15) / .018), 2), (.16, voice((130, 158, 120), .24, UH, .35), .6), (.42, lp(nz(.2), 600) * np.exp(-T(.2) / .025), 2.2), (.44, cloth(.22), .3)]), .5); save('hold', seq(.9, [(0, res(nz(.75), np.linspace(900, 1700, len(T(.75))), 420) * np.sin(np.pi * T(.75) / .75) ** 1.3, 1)]), .22)
