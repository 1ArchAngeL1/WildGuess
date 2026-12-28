"""Where bullets and blades end up: wood, stone, earth, metal and fur, rounds that skip off rock or pass close to an ear, and the knife.
The cries are the recorded monkeys of sounds_voices.py, higher and shorter. Usage: sounds_shots.py <Audio folder>, after the other sound scripts"""
import os, sys, wave
import numpy as np
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sounds_more.py')).read(); exec(src[:src.index("# ---- the hunter's body")]); rs = np.random.RandomState(23)
def read(n): w = wave.open(f'{out}/{n}.wav'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768.; return x[::w.getnchannels()]
def speed(x, r): r = np.broadcast_to(np.interp(np.linspace(0, 1, 512), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)), (512,)); n = int(len(x) / r.mean()); at = np.cumsum(np.interp(np.linspace(0, 1, n), np.linspace(0, 1, 512), r)); return np.interp(at[at < len(x) - 1], np.arange(len(x)), x)
def knock(f, d, L=.3): t = T(L); return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.4 * np.exp(-t / .006))) / SR) * np.exp(-t / d)
def grit(L, n, lo, hi, d=.004):                                 # small pieces falling back down
    x = np.zeros(int(SR * L))
    for _ in range(n): i = int(rs.rand() ** 1.6 * (len(x) - 900)); k = T(.02); x[i:i + len(k)] += np.sin(2 * np.pi * (lo + rs.rand() * (hi - lo)) * k + rs.rand() * 6) * np.exp(-k / d) * rs.rand() * (1 - i / len(x))
    return x

save('thwack', seq(.34, [(0, knock(130, .040), 1.1), (0, lp(nz(.2), 1500) * np.exp(-T(.2) / .012), 2.4), (.012, hp(lp(nz(.2), 5200), 900) * np.exp(-T(.2) / .020), .35)]), .75)
save('hitwood', seq(.5, [(0, hp(nz(.05), 1800) * np.exp(-T(.05) / .003), .5), (0, res(nz(.3), 620, 120) * np.exp(-T(.3) / .035), 3.2), (0, res(nz(.3), 1340, 180) * np.exp(-T(.3) / .02), 1.8), (0, knock(190, .035), .9), (.05, grit(.42, 26, 900, 2600, .003), .22)]), .7)
save('hitstone', seq(.6, [(0, hp(nz(.08), 2400) * np.exp(-T(.08) / .004), .9), (0, ping((2150, 3480, 5230), .012, .1), .30), (0, knock(260, .018), .8), (.03, grit(.55, 60, 2400, 6800, .003), .26)]), .7)
save('hitdirt', seq(.55, [(0, knock(95, .050), 1.1), (0, lp(nz(.35), 900) * np.exp(-T(.35) / .035), 3.2), (.04, lp(hp(nz(.5), 700), 3200) * np.exp(-T(.5) / .12) * (np.abs(lp(nz(.5), 45)) * 9), .30)]), .65)
save('hitmetal', seq(.9, [(0, hp(nz(.05), 2600) * np.exp(-T(.05) / .002), .6), (0, ping((820, 1370, 2240, 3560, 5120), .30, .85, (.5, .8, 1, .6, .4)), .55), (0, knock(300, .02), .5)]), .65)
def whine(L, f0, f1, wob): t = T(L); f = f1 + (f0 - f1) * np.exp(-t / (L * .42)); f = f * (1 + .035 * np.sin(2 * np.pi * wob * t)); p = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(p) + .45 * np.sin(2.01 * p) + .22 * np.sin(3.02 * p)) * (.7 + .3 * np.sin(2 * np.pi * wob * t)) * np.exp(-t / (L * .36)) * np.minimum(t / .006, 1)
save('ricochet', seq(.95, [(0, hp(nz(.05), 2400) * np.exp(-T(.05) / .003), .7), (.004, whine(.9, 3900, 1250, 46), .55), (.004, res(nz(.6), 3000, 700) * np.exp(-T(.6) / .10), .5)]), .6)
save('whiz', seq(.42, [(0, hp(nz(.03), 1500) * np.exp(-T(.03) / .0022), 1.6), (0, knock(700, .004, .05), .7), (.004, res(nz(.36), np.linspace(4600, 1300, len(T(.36))), 800) * np.exp(-T(.36) / .07), 1.1)]), .75)
save('knifeswing', seq(.34, [(0, swish(.24, 700, 4300, 1.9), 1), (.05, res(nz(.2), np.linspace(2600, 5200, len(T(.2))), 380) * np.sin(np.pi * T(.2) / .2) ** 2, .35), (0, cloth(.3), .10)]), .5)
save('knifecut', seq(.42, [(0, hp(lp(nz(.2), 7000), 1400) * np.sin(np.pi * T(.2) / .2) ** 1.5, .5), (.05, knock(140, .035, .3), .9), (.05, lp(nz(.25), 1600) * np.exp(-T(.25) / .022), 1.7)]), .65)
save('knifedraw', seq(.55, [(0, cloth(.2), .22), (.05, hp(lp(nz(.26), np.linspace(3200, 7800, len(T(.26)))), 1900) * np.linspace(.3, 1, len(T(.26))) ** 1.4, .5), (.29, ping((3380, 5110, 7240), .10, .26), .20)]), .45)
env = lambda x, a=.006, d=.35: x * np.minimum(T(9)[:len(x)] / a, 1) * np.exp(-T(9)[:len(x)] / d)
a1, a2 = read('ape1'), read('ape3'); loud = lambda x, L: (lambda e, n: x[max(0, int(np.argmax(np.convolve(e, np.ones(n), 'valid')))):][:n])(x ** 2, int(L * SR))
save('yowl1', seq(.72, [(0, env(speed(loud(a1, .9), (1.75, 1.95, 1.35)), .01, .5), 1)]), .85); save('yowl2', seq(.62, [(0, env(speed(loud(a2, .8), (1.55, 1.9, 1.45)), .01, .4), 1)]), .85)
low = ((300, 90, 1), (760, 140, .7), (1700, 220, .25)); save('grunt', seq(.62, [(0, voice((190, 240, 130), .34, low, .5), 1), (.36, voice((150, 110), .20, low, .7), .5)]), .8)
