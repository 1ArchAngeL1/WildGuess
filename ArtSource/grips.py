"""Settles a hand on a gun: the whole hand and every finger joint move together until skin rests on the surface.

A gun is many overlapping pieces, so "inside" is worked out once on a grid (rays in several directions vote), and the search then only looks things up in it.
"""
import math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import hands as H


class Field:
    """Signed distance on a grid round a box; far = anything outside the box."""
    def __init__(s, V, F, lo, hi, step=.0025, solid=True):
        s.lo, s.step = np.asarray(lo, float), step; n = np.ceil((np.asarray(hi, float) - s.lo) / step).astype(int) + 1; s.n = n; tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(map(int, f)) for f in F]); D = np.empty(n)
        dirs = [Vector(d).normalized() for d in ((1, .013, .021), (-.017, 1, .011), (.019, -.023, 1), (-1, .031, -.012), (.011, -1, .027))]
        for i in range(n[0]):
            for j in range(n[1]):
                for k in range(n[2]):
                    p = Vector(s.lo + np.array((i, j, k)) * step); co, no, _, d = tree.find_nearest(p); d = 1. if co is None else d
                    if d < .045 and (not solid and (p - co) @ no < 0 or solid and s.inside(tree, p, dirs)): d = -d
                    D[i, j, k] = d
        s.D = D
    @staticmethod
    def inside(tree, p, dirs):
        votes = 0
        for d in dirs:
            q, w = p, 0
            for _ in range(40):
                hit, no, _, _ = tree.ray_cast(q, d, .5)
                if hit is None: break
                w += 1 if no @ d > 0 else -1; q = hit + d * 2e-5
            votes += w > 0
        return votes * 2 > len(dirs)
    def at(s, P):
        q = np.clip((P - s.lo) / s.step, 0, s.n - 1.001); i = q.astype(int); f = q - i; x, y, z = i.T; a, b, c = f.T; D = s.D; g = lambda u, v, w: D[x + u, y + v, z + w]
        return ((g(0, 0, 0) * (1 - a) + g(1, 0, 0) * a) * (1 - b) + (g(0, 1, 0) * (1 - a) + g(1, 1, 0) * a) * b) * (1 - c) + ((g(0, 0, 1) * (1 - a) + g(1, 0, 1) * a) * (1 - b) + (g(0, 1, 1) * (1 - a) + g(1, 1, 1) * a) * b) * c


class Skin:
    """Which bits of the hand ought to touch, and how much each matters."""
    def __init__(s, hand):
        s.h = h = hand; names = h.bones(); s.keep = np.nonzero((h.V[:, 0] > .004) & (h.W[:, 0] < .3))[0][::2]; V, N, W = h.V[s.keep], h.N[s.keep], h.W[s.keep]; s.V, s.W = V, W; s.pad = {}; own = W.argmax(1)
        s.pad['palm'] = (N[:, 1] > .35) & (V[:, 0] > .016) & (V[:, 0] < .098) & np.isin(own, [1] + [names.index(f + '1') for f in H.FINGERS])
        for f in H.FINGERS:
            for k in range(3): u = np.cross(H.unit(h.J[f][k + 1] - h.J[f][k]), h.hinge[f, k]); s.pad[f, k] = (own == names.index(f'{f}{k + 1}')) & (N @ u < -.35)


LIMIT = dict(thumb=((-35, 40), (-10, 55), (-10, 65), (-40, 40), (-45, 45)), finger=((-6, 96), (0, 108), (0, 72), (-13, 13), (-12, 12)))
def settle(skin, fields, grip, weights, targets={}, shift=.028, tilt=24, rounds=5200, seed=1, deep=.0012, look=1., wrist=40, quiet=False):
    """grip: weapons.Grip, its place and pose are the start. weights: {'palm': 1, ('middle',0): .5 ...}. targets: {finger: (point, how much)} for the pad of the last joint."""
    h = skin.h; fore = grip.fore; rs = np.random.RandomState(seed); G0, o0 = grip.G.copy(), grip.o.copy(); fs = H.FINGERS; x0 = np.zeros(6 + 25)
    for i, f in enumerate(fs): p = list(grip.pose.get(f, (0,) * 5)) + [0] * 5; x0[6 + i * 5:11 + i * 5] = p[:5]
    lo = np.r_[[-tilt] * 3, [-shift] * 3, np.concatenate([[a for a, b in LIMIT['thumb' if f == 'thumb' else 'finger']] for f in fs])]; hi = np.r_[[tilt] * 3, [shift] * 3, np.concatenate([[b for a, b in LIMIT['thumb' if f == 'thumb' else 'finger']] for f in fs])]
    parts = [(np.nonzero(skin.pad[k])[0], w) for k, w in weights.items() if skin.pad[k].any()]; tips = {f: h.J[f][3] - h.J[f][2] for f in fs}
    def unpack(x): R = H.turn((0, 0, 1), x[2]) @ H.turn((0, 1, 0), x[1]) @ H.turn((1, 0, 0), x[0]); return R @ G0, o0 + x[3:6], {f: list(x[6 + i * 5:11 + i * 5]) for i, f in enumerate(fs)}
    def cost(x, tell=False):
        G, o, pose = unpack(x); P = o + h.pose(pose, skin.V, skin.W) @ G.T; d = np.min([f.at(P) for f in fields], 0); e = 0; t = 0
        for ix, w in parts: g = np.maximum(d[ix] - .0006, 0); e += w * np.minimum(g, .03).mean() * 1000; t += w
        e /= max(t, 1e-6); into = np.maximum(-d - deep, 0); e += (into ** 2).mean() * 4e6 + into.max() * 260
        fr = h.frames(pose); jt = {}
        for f in fs: jt[f] = [fr[f, k][1] for k in range(3)] + [fr[f, 2][1] + fr[f, 2][0] @ tips[f]]
        for f, (goal, w) in targets.items():
            R, at = fr[f, 2]; bend = R @ np.cross(h.hinge[f, 2], H.unit(tips[f])); p = o + G @ (at + R @ (tips[f] * .72) + bend * .0075); e += w * np.linalg.norm(p - np.asarray(goal)) * 1000 * .30
        for a, b in (('index', 'middle'), ('middle', 'ring'), ('ring', 'pinky')):                                  # neighbours lie side by side, never through each other
            for k in (1, 2, 3): e += max(0, .0165 - np.linalg.norm(jt[a][k] - jt[b][k])) * 420
            pa, pb = pose[a], pose[b]
            if a != 'index': e += (abs(pa[0] - pb[0]) + abs(pa[1] - pb[1])) * .006
        a = G[:, 0]; arm = o + (fore[None, :] * .6 - a[None, :] * .4) / np.linalg.norm(fore * .6 - a * .4) * np.array((.035, .07, .105, .14, .18))[:, None]; e += np.maximum(.036 - np.min([f.at(arm) for f in fields], 0), 0).sum() * 130          # the forearm goes past the gun, not through it
        e += max(0, math.degrees(math.acos(np.clip(-a @ fore, -1, 1))) - wrist) * .10                          # and the wrist does not break
        for f in fs[1:]: e += max(0, abs(pose[f][2] - pose[f][1] * .62) - 14) * .03 + (abs(pose[f][3]) + abs(pose[f][4])) * .008
        e += (np.abs(x[:3]) / 24).sum() * .35 * look + (np.abs(x[3:6]) / .02).sum() * .12 * look + np.abs(np.array(pose['thumb']) - x0[6:11]).sum() * .004
        return (e, d, into.max()) if tell else e
    span = np.r_[[7] * 3, [.007] * 3, [16, 18, 12, 5, 5] * 5]; best, score = x0.copy(), cost(x0); mean, sig, was = best.copy(), 1., score
    for r in range(rounds // 40):                                                                                       # a small evolution search: many tries round the best, the spread following what works
        X = np.clip(mean + rs.randn(40, 31) * span * sig * (rs.rand(40, 31) < .45), lo, hi); X[0] = np.clip(best + rs.randn(31) * span * sig * .15, lo, hi); c = np.array([cost(x) for x in X]); q = np.argsort(c)[:9]
        if c[q[0]] < score: best, score = X[q[0]].copy(), c[q[0]]; sig = min(sig * 1.06, 1.4)
        else: sig = max(sig * .955, .03)
        mean = mean * .35 + (X[q].mean(0) * .4 + best * .6) * .65
    G, o, pose = unpack(best); e, d, deepest = cost(best, True); grip.G, grip.o, grip.pose = G, o, {f: [round(float(v), 1) for v in p] for f, p in pose.items()}
    grip.score = score
    if quiet: return grip
    say = {('palm' if k == 'palm' else k[0][0] + str(k[1])): round(float(np.maximum(d[skin.pad[k]], 0).mean() * 1000), 1) for k in weights}
    print('SETTLED', grip.name, 'left' if grip.left else 'right', f'cost {was:.1f} -> {score:.2f}, mean gaps mm {say}, deepest {deepest * 1000 + deep * 1000:.1f} mm, moved {np.round((o - o0) * 1000, 1)} mm, turned {np.round(best[:3], 1)}'); return grip


def best(tries, **k):
    """Runs the search from several starts and keeps the most natural result. tries: functions that settle one start."""
    got = min((t() for t in tries), key=lambda g: g.score); print('BEST', got.name, 'left' if got.left else 'right', round(got.score, 2), 'pointing', got.G[:, 0].round(2), 'palm', got.G[:, 1].round(2)); return got


def every(palm=1.6, inner=1., tips=1.1, skip=()): w = {'palm': palm}; w.update({(f, k): (inner if k < 2 else tips) for f in H.FINGERS if f not in skip for k in range(3)}); return w
