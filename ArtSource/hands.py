"""Rigged, modular hands made from Blender Studio's CC0 "Hand - Stylized" mesh (see third_party/README.md).

Everything is worked out once in a hand frame and then placed on either arm:
    a = along the fingers, b = out of the palm, c = towards the thumb, origin = wrist.
Palette masks for the Hands slot: A nails and metal, B leather, C skin, D dark details.
"""
import math, os
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A, B, C, D = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0)
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
SETS = dict(thumb=(288, 285, 284), index=(278, 283, 282), middle=(277, 279, 272), ring=(280, 274, 275), pinky=(281, 286, 276)); PALM, WRIST, CAP = 273, 262, 287
CREASE = .022                                       # the wrist joint sits this far below the top of the source mesh


def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-9)
def turn(axis, deg):
    x, y, z = unit(axis); t = math.radians(deg); c, s = math.cos(t), math.sin(t); k = 1 - c
    return np.array(((c + x * x * k, x * y * k - z * s, x * z * k + y * s), (y * x * k + z * s, c + y * y * k, y * z * k - x * s), (z * x * k - y * s, z * y * k + x * s, c + z * z * k)))
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Hand:
    """The base hand in hand space, with joints and skin weights."""
    def __init__(s, level=1):
        raw = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'third_party', 'hand_stylized.npz')); V = raw['V'].astype(float); V = np.c_[-V[:, 2] - CREASE, V[:, 1], V[:, 0]]; fs = raw['fs'].astype(int); F = [tuple(int(i) for i in f if i >= 0) for f in raw['F'][fs != CAP]]; fs = list(fs[fs != CAP])
        vol = sum(np.dot(V[list(f)].mean(0), np.cross(V[f[2]] - V[f[0]], V[f[-1]] - V[f[1]])) for f in F); F = F if vol > 0 else [f[::-1] for f in F]
        cnt = {(f[k], f[(k + 1) % len(f)]) for f in F for k in range(len(f))}; nxt = {b: a for a, b in cnt if (b, a) not in cnt}; loop = [next(iter(nxt))]      # the open wrist: carried on up the arm, a little wider as it goes
        while nxt[loop[-1]] != loop[0]: loop.append(nxt[loop[-1]])
        mid = V[loop].mean(0); ring = loop
        for r in range(1, 6): new = [len(V) + q for q in range(len(ring))]; V = np.vstack([V, mid + (V[loop] - mid) * (1, 1 + .05 * r, 1 + .03 * r) - (.0125 * r, 0, 0)]); F += [(ring[q], new[q], new[(q + 1) % len(ring)], ring[(q + 1) % len(ring)]) for q in range(len(ring))]; fs += [WRIST] * len(ring); ring = new
        vol = lambda f: np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]), V[list(f)].mean(0) * (0, 1, 1) - mid * (0, 1, 1)); F = [f if q < len(F) - 5 * len(loop) or vol(f) > 0 else f[::-1] for q, f in enumerate(F)]
        me = bpy.data.meshes.new('hand'); me.from_pydata([tuple(v) for v in V], [], F); me.attributes.new('set', 'INT', 'FACE').data.foreach_set('value', fs); o = bpy.data.objects.new('hand', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = level; m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        s.V = np.array([v.co for v in m.vertices], float); s.F = np.array([p.vertices[:] for p in m.polygons], int); used = np.unique(s.F); re = np.zeros(len(s.V), int); re[used] = np.arange(len(used)); s.V, s.F = s.V[used], re[s.F]; s.fs = np.array([a.value for a in m.attributes['set'].data]); bpy.data.objects.remove(o)
        s.N = s.normals(s.V, s.F); s.sets = [set() for _ in s.V]
        for f, k in zip(s.F, s.fs):
            for i in f: s.sets[i].add(int(k))
        s.joints(); s.weigh(); s.tree = BVHTree.FromPolygons([tuple(v) for v in s.V], [tuple(map(int, f)) for f in s.F])

    @staticmethod
    def normals(V, F):
        q = V[F]; n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); N = np.zeros_like(V)
        for k in range(F.shape[1]): np.add.at(N, F[:, k], n)
        return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

    def edge(s, x, y): return s.V[[i for i, t in enumerate(s.sets) if x in t and y in t]].mean(0)

    def joints(s):
        """J[finger] = knuckle, middle joint, last joint, tip; rad = how thick the finger is along each bone."""
        s.J, s.rad = {}, {}
        for f in FINGERS:
            p, m, d = SETS[f]; e0, e1, e2 = s.edge(PALM, p), s.edge(p, m), s.edge(m, d); own = s.V[[i for i, t in enumerate(s.sets) if d in t]]; ax = unit(e2 - e1); end = e2 + ax * ((own - e2) @ ax).max(); s.J[f] = [np.array((.022, .010, .017)) if f == 'thumb' else e0 - unit(e1 - e0) * .021 + np.array((0, -.0015, 0)), e1, e2, end]
            s.rad[f] = [float(np.mean([np.linalg.norm(np.cross(v - s.J[f][k], unit(s.J[f][k + 1] - s.J[f][k]))) for v in s.V[[i for i, t in enumerate(s.sets) if t == {q}]]])) for k, q in enumerate((p, m, d))]
        s.up = np.array((0, 1., 0)); s.hinge = {}
        for f in FINGERS:
            for k in range(3): d = unit(s.J[f][k + 1] - s.J[f][k]); to = np.array((.10, .60, -.80)) if f == 'thumb' else s.up; s.hinge[f, k] = unit(np.cross(d, to))

    def bones(s): return ['fore', 'hand'] + [f'{f}{k + 1}' for f in FINGERS for k in range(3)]

    def weigh(s):
        """Smooth joint weights: each finger only ever bends with itself; the palm eases into the knuckles and the forearm."""
        names = s.bones(); W = np.zeros((len(s.V), len(names))); ix = {n: i for i, n in enumerate(names)}
        owner = {k: f for f in FINGERS for k in SETS[f]}
        for i, v in enumerate(s.V):
            own = [owner[k] for k in s.sets[i] if k in owner]; f = own[0] if own else None
            if f is None:                                                                    # palm and wrist
                w = float(smooth(.010, -.022, v[0])); W[i, ix['fore']] = w; rest = 1 - w; pull = 0
                for g in FINGERS:
                    j0, j1 = s.J[g][0], s.J[g][1]; ax = unit(j1 - j0); t = (v - j0) @ ax; side = np.linalg.norm(v - j0 - ax * t)
                    if g == 'thumb': k = float(smooth(-.010, .040, t) * smooth(.036, .016, side))
                    else: k = float(smooth(-.012, .014, t) * smooth(.019, .010, side))
                    W[i, ix[g + '1']] += k; pull += k
                if pull > 1: W[i, [ix[g + '1'] for g in FINGERS]] /= pull; pull = 1
                W[i, [ix[g + '1'] for g in FINGERS]] *= rest; W[i, ix['hand']] = rest * (1 - pull); continue
            js = s.J[f]; t1 = (v - js[1]) @ unit(unit(js[2] - js[1]) + unit(js[1] - js[0])); t2 = (v - js[2]) @ unit(unit(js[3] - js[2]) + unit(js[2] - js[1])); r = .0085 if f != 'thumb' else .011
            k0 = float(smooth(-.012, .016, (v - js[0]) @ unit(js[1] - js[0]))) if f != 'thumb' else float(smooth(-.010, .034, (v - js[0]) @ unit(js[1] - js[0])))
            k1, k2 = float(smooth(-r, r, t1)), float(smooth(-r * .8, r * .8, t2)); W[i, ix[f + '1']] = k0 * (1 - k1); W[i, ix[f + '2']] = k0 * k1 * (1 - k2); W[i, ix[f + '3']] = k0 * k1 * k2; W[i, ix['hand']] = 1 - k0
        # relax across edges so creases stay soft
        nb = [set() for _ in s.V]
        for f in s.F:
            for k in range(4): nb[f[k]].add(f[(k + 1) % 4]); nb[f[(k + 1) % 4]].add(f[k])
        nb = [list(x) for x in nb]
        for _ in range(3): W = np.array([.5 * W[i] + .5 * W[nb[i]].mean(0) for i in range(len(W))])
        idx = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, idx, 0, 1); s.W = W / W.sum(1, keepdims=True)

    @staticmethod
    def seg(P, a, b): d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1)

    # ---- posing (hand space). pose: finger -> (bend1, bend2, bend3, spread, roll)
    def frames(s, pose):
        """Rotation and origin of each finger bone for a pose."""
        o = {}
        for f in FINGERS:
            b1, b2, b3, sp, ro = (tuple(pose.get(f, ())) + (0,) * 5)[:5]; R = np.eye(3); at = s.J[f][0]
            for k, bend in enumerate((b1, b2, b3)):
                L = turn(s.hinge[f, k], bend)
                if k == 0: L = turn((0, 1, 0), sp) @ turn((1, 0, 0), ro) @ L
                if k: at = at + R @ (s.J[f][k] - s.J[f][k - 1])
                R = R @ L; o[f, k] = (R, at)
        return o

    def pose(s, pose, V=None, W=None):
        V, W = s.V if V is None else V, s.W if W is None else W; fr = s.frames(pose); P = V * W[:, :2].sum(1, keepdims=True); i = 2
        for f in FINGERS:
            for k in range(3): R, at = fr[f, k]; P = P + W[:, i:i + 1] * ((V - s.J[f][k]) @ R.T + at); i += 1
        return P

    # ---- pieces for wg_tex.Part: all in hand space, weighted to the hand's own bones
    def surf(s, p): return np.array(s.tree.find_nearest(Vector(p))[0])
    def weights_at(s, P):
        """Weights of the nearest bit of skin."""
        o = np.zeros((len(P), s.W.shape[1]))
        for i, p in enumerate(P):
            co, _, f, _ = s.tree.find_nearest(Vector(p)); q = s.F[f]; w = 1 / (np.linalg.norm(s.V[q] - np.array(co), axis=1) + 1e-5); o[i] = (s.W[q] * w[:, None]).sum(0) / w.sum()
        return o
    def side(s, f): return unit(np.cross(unit(s.J[f][2] - s.J[f][0]), s.hinge[f, 0]))               # out of the back of a finger

    def patch(s, o, x, y, up, w, h, rise, e=3.2, seg=24, prof=((.30, 1), (.62, 1), (.84, .96), (.94, .78), (1., .30), (1.02, -.5)), lift=0., bow=0.):
        """A pad laid on the surface: rounded outline, soft edge, tucked under at the rim."""
        o, x, up = np.asarray(o, float), unit(x), unit(up); y = unit(np.asarray(y, float) - x * (np.asarray(y, float) @ x)); V = []; tree = s.tree
        def on(p): hit = tree.ray_cast(Vector(p + up * .02), Vector(-up), .05); return (np.array(hit[0]), np.array(hit[1])) if hit[0] is not None else ((lambda q: (np.array(q[0]), np.array(q[1])))(tree.find_nearest(Vector(p))))
        q, n = on(o); V.append(q + unit(n + up) * (rise + lift + bow))
        for r, k in prof:
            for j in range(seg):
                t = 2 * math.pi * j / seg; c, z = math.cos(t), math.sin(t); R = r / (abs(c) ** e + abs(z) ** e) ** (1 / e); q, n = on(o + x * (c * R * w) + y * (z * R * h)); V.append(q + unit(n + up * .5) * (rise * k + lift + bow * max(0, 1 - r * r)))
        F = [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)] + [(1 + i * seg + j, 1 + (i + 1) * seg + j, 1 + (i + 1) * seg + (j + 1) % seg, 1 + i * seg + (j + 1) % seg) for i in range(len(prof) - 1) for j in range(seg)]; V = np.array(V)
        if np.cross(V[F[0][1]] - V[0], V[F[0][2]] - V[0]) @ up < 0: F = [f[::-1] for f in F]
        return V, F, s.weights_at(V)

    def shell(s, lift, keep=None):
        """The leather itself: the hand puffed out, optionally only some of its faces. Returns V, F, W, N and the open edges as loops."""
        F = s.F if keep is None else s.F[keep]; used = np.unique(F); re = -np.ones(len(s.V), int); re[used] = np.arange(len(used)); F = re[F]; V, N, W = s.V[used] + s.N[used] * np.asarray(lift if np.isscalar(lift) else lift[used][:, None]), s.N[used], s.W[used]; cnt = {(int(f[k]), int(f[(k + 1) % 4])) for f in F for k in range(4)}; nxt = {a: b for a, b in cnt if (b, a) not in cnt}; loops = []
        while nxt:
            i = next(iter(nxt)); loop = [i]
            while nxt.get(loop[-1]) not in (None, i): loop.append(nxt.pop(loop[-1]))
            nxt.pop(loop[-1], None); loops += [loop] if len(loop) > 5 else []
        return V, F, W, N, loops

    def hem(s, P, N, W, r, flat=1., m=8, inset=.35, relax=6):
        """A rolled or folded edge round an opening."""
        Q, M, w = P.copy(), N.copy(), W
        for _ in range(relax): Q = Q * .5 + (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) * .25; M = M * .5 + (np.roll(M, 1, 0) + np.roll(M, -1, 0)) * .25
        t = np.roll(Q, -1, 0) - np.roll(Q, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); M -= t * (M * t).sum(1, keepdims=True); M /= np.linalg.norm(M, axis=1, keepdims=True); S = np.cross(t, M); n = len(Q); V = np.vstack([Q - M * r * inset + M * math.cos(2 * math.pi * j / m) * r + S * math.sin(2 * math.pi * j / m) * r * flat for j in range(m)]); F = [(j * n + q, j * n + (q + 1) % n, ((j + 1) % m) * n + (q + 1) % n, ((j + 1) % m) * n + q) for j in range(m) for q in range(n)]; C = np.tile(Q - M * r * inset, (m, 1)); f = F[0]
        if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[f[0]] - C[f[0]]) < 0: F = [f[::-1] for f in F]
        return V, F, np.tile(w, (m, 1))

    def band(s, a, height, prof, lift=.0016, seg=44, tilt=0.):
        """A strap round the wrist. prof: (along, out) points from edge to edge, along in half-widths."""
        near = s.V[np.abs(s.V[:, 0] - a) < .008]; mid = near.mean(0); mid[0] = a; V, m = [], len(prof)
        for j in range(seg):
            t = 2 * math.pi * j / seg; d = np.array((0, math.cos(t), math.sin(t)))
            for u, h in prof: o = mid + (u * height + tilt * math.cos(t), 0, 0); hit = s.tree.ray_cast(Vector(o), Vector(d), .08); V.append(o + d * ((hit[3] if hit[0] else .028) + lift + h))
        V = np.array(V); F = [(j * m + k, j * m + k + 1, ((j + 1) % seg) * m + k + 1, ((j + 1) % seg) * m + k) for j in range(seg) for k in range(m - 1)]; f = F[len(F) // 2 // (m - 1) * (m - 1) + m // 2]
        if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[f[0]] - mid) < 0: F = [f[::-1] for f in F]
        return V, F, s.weights_at(V)

    # ---- the two gloves and the bare fingers, as wg_tex Parts in hand space
    def dress(s, part, full):
        import wg_tex as T
        B2, D2 = np.array(B, float), np.array((0, .10, 0)); a = s.V[:, 0]; loose = smooth(-.012, -.050, a) * .0022; lift = .0017 + loose
        if full: V, F, W, N, loops = s.shell(lift)
        else:
            c = s.V[s.F].mean(1); keep = np.zeros(len(s.F), bool)
            for i, (k, m) in enumerate(zip(s.fs, c)):
                f = next((f for f in FINGERS if k in SETS[f]), None); keep[i] = f is None or ((m - s.J[f][0]) @ unit(s.J[f][1] - s.J[f][0])) < np.linalg.norm(s.J[f][1] - s.J[f][0]) * (.80 if f == 'thumb' else .74) and k == SETS[f][0]
            V, F, W, N, loops = s.shell(lift, keep)
        part.add(V, F, W, 'glove', B2, .34, N=N)
        for l in loops: wide = len(l) > 40 and V[l, 0].mean() < -.05; part.add(*s.hem(V[l], N[l], W[l], .0026 if wide else .0017, 1.5 if wide else 1.2), 'hem', B2 * .55, .30, dense=.8)
        # wrist strap with a tab and a metal loop
        part.add(*s.band(-.0135, .0095, ((-1, -.0012), (-1, .0008), (-.90, .0019), (0, .0022), (.90, .0019), (1, .0008), (1, -.0012)), lift=.0022), 'strap', D2, .34)
        back = np.array((0, -1., 0)); o = s.surf((-.0135, -.05, -.004)); part.add(*s.patch(o, (0, 0, 1), (1, 0, 0), back, .0155, .0085, .0016, e=4.5, lift=.0036), 'tab', D2, .36)
        o = s.surf((-.0135, -.05, .0165)); V, F, w = s.patch(o, (0, 0, 1), (1, 0, 0), back, .0042, .0122, .0022, e=5, seg=20, prof=((.55, .15), (.62, .9), (.80, 1), (.95, .9), (1.02, .3), (1.04, -.6)), lift=.0040); part.add(V, F, w, 'metal', (0, 0, 0), .88)
        if full:                                                                                 # padded guards over the knuckles and fingers
            for f in FINGERS[1:]:
                j = s.J[f]; ax = unit(j[1] - j[0]); up = s.side(f); sd = np.cross(ax, up); r = s.rad[f][0]
                part.add(*s.patch(s.surf(j[0] + up * .02 + ax * .002), ax, sd, up, .0112, r * .80, .0034, e=2.6, lift=.0015), 'pad', D2, .30); m = j[0] + (j[1] - j[0]) * .66; part.add(*s.patch(s.surf(m + up * .02), ax, sd, up, .0095, r * .66, .0021, e=3.4, seg=20, lift=.0014), 'pad', D2, .30)
                m = j[1] + (j[2] - j[1]) * .52; part.add(*s.patch(s.surf(m + up * .02), ax, sd, up, .0070, s.rad[f][1] * .62, .0017, e=3.4, seg=18, lift=.0014), 'pad', D2, .30)
            j = s.J['thumb']; ax = unit(j[1] - j[0]); up = unit(np.cross(ax, s.hinge['thumb', 1])) * -1; up = up if up @ np.array((0, -1, .4)) > 0 else -up; m = j[1] + (j[2] - j[1]) * .45; part.add(*s.patch(s.surf(m + up * .02), unit(j[2] - j[1]), np.cross(ax, up), up, .0105, .0085, .0022, e=3.4, seg=20, lift=.0014), 'pad', D2, .30)
        else:
            cover = np.array([k == PALM and .014 < m[0] < .085 for k, m in zip(s.fs, s.V[s.F].mean(1))]) | (s.V[s.F].mean(1)[:, 0] < .004); F = s.F[~cover]; tone = np.tile(np.array(C, float), (len(s.V), 1)); part.add(s.V, F, s.W, 'skin', tone, .30, N=s.N)
            for f in FINGERS:
                j = s.J[f]; ax = unit(j[3] - j[2]); up = unit(np.cross(ax, s.hinge[f, 2])); up = up if up @ np.array((0, -1, .35)) > 0 else -up; L = np.linalg.norm(j[3] - j[2]); r = s.rad[f][2]
                part.add(*s.patch(s.surf(j[2] + ax * L * .66 + up * .02), ax, np.cross(ax, up), up, L * .33, r * .66, .0007, e=2.7, seg=24, prof=((.4, 1), (.75, 1), (.92, .9), (.99, .5), (1.02, -.6)), lift=.0002, bow=.0002), 'nail', np.array(A) * .75 + np.array(C) * .25, .52)

    def paint(s, full):
        def go(p):
            g = p.of('glove'); P = p.P; back = smooth(-.1, .5, -p.N[:, 1]); palm = smooth(.1, .6, p.N[:, 1]); pr = lambda q: s.surf(q)
            down = lambda a, c, d=-1: np.array(s.tree.ray_cast(Vector((a, d * .05, c)), Vector((0, -d, 0)), .1)[0] or s.surf((a, d * .02, c)))
            tips = {}
            for f in FINGERS:                                                                 # a seam up one side of every finger, over the tip and down the other
                j = s.J[f]; up = s.side(f) if f != 'thumb' else unit(np.cross(unit(j[2] - j[1]), s.hinge[f, 1])) * (1 if np.cross(unit(j[2] - j[1]), s.hinge[f, 1]) @ np.array((0, -1, .4)) > 0 else -1); ax = unit(j[3] - j[1]); sd = np.cross(ax, up); q = []
                for sg in (1, -1):
                    leg = [pr(j[k] + (j[k + 1] - j[k]) * t + (sd * sg + up * .30) * s.rad[f][k] * 1.2) for k, t in ((0, .52), (0, .8), (1, .1), (1, .5), (2, .1), (2, .45), (2, .75))]; q += leg if sg > 0 else [pr(j[3] + ax * .01 + up * .002)] + leg[::-1]
                if full: p.seam(q, g, .0008, .0011, stitch=(.0021,), gap=.0030)
                else: p.seam(q[:4], g, .0008, .0011, stitch=(.0021,), gap=.0030); p.seam(q[-4:], g, .0008, .0011, stitch=(.0021,), gap=.0030)
                for k in (0, 1, 2):                                                           # creases where it bends
                    x = unit(j[min(k + 1, 3)] - j[k]); w = g & (np.linalg.norm(P - j[k], axis=1) < .024); t = (P[w] - j[k]) @ x + noise_(P[w]) * .0011; inner = smooth(.0, .6, -(p.N[w] @ up)); outer = 1 - inner
                    for o, d in ((-.0042, .0007), (0, .0011), (.0040, .0008)): e = np.exp(-((t - o) / .00085) ** 2) * inner * d * (0 if k == 0 else 1); p.h[w] -= e; p.ao[w] *= 1 - e * 380
                    for o in (-.0052, -.0017, .0017, .0052): e = np.exp(-((t - o) / .0009) ** 2) * outer * .00042 * (0 if k == 0 else 1); p.h[w] -= e; p.ao[w] *= 1 - e * 300
            for c0, c1 in ((.0215, .010), (-.0015, -.001), (-.0245, -.0125)): p.seam([down(a, c0 + (c1 - c0) * t) for t in np.linspace(0, 1, 12) for a in [.092 - .062 * t]], g & (back > .3), -.0011, .0015)       # three raised lines on the back
            loop = [down(.052 + .034 * math.cos(t) * (1 if math.cos(t) > 0 else 1.15), -.004 + .029 * math.sin(t) * (1 - .18 * math.cos(t)), 1) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]; p.seam(loop, g & (palm > .3), .0007, .0011, stitch=(.0022,), closed=True)
            q = (P[:, 0] - .052) / .035, (P[:, 2] + .004) / .030; inside = g & (palm > .3) & (q[0] ** 2 + q[1] ** 2 < 1); p.h[inside] += .0004; p.mask[inside] *= .62                   # palm patch, darker and grippier
            j = s.J['thumb']; ax = unit(j[1] - j[0]); m = j[0] + (j[1] - j[0]) * .60; u = unit(np.cross(ax, (0, 1, 0))); v = np.cross(ax, u); ring = [s.tree.ray_cast(Vector(m), Vector(u * math.cos(t) + v * math.sin(t)), .04)[0] for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]; ring = [np.array(r) for r in ring if r is not None]
            if len(ring) > 12: p.seam(ring, g, .0008, .0012, stitch=(.0022,), closed=True)
            c = P[:, 0]; w = g & (c < .012); ang = np.arctan2(P[w, 2], P[w, 1]); gather = np.exp(-((c[w] + .0135) / .016) ** 2); p.h[w] += np.sin(ang * 26 + noise_(P[w]) * 1.5) * .0008 * gather; p.ao[w] *= 1 - .25 * gather * (np.sin(ang * 26 + noise_(P[w]) * 1.5) < 0)          # gathered where the strap pulls it in
            for a_, d in ((-.0665, .0004), (-.0625, .0004)): w = g & (np.abs(c - a_) < .003); u = (np.arctan2(P[w, 2], P[w, 1]) * .030 / .0034) % 1; e = np.exp(-((c[w] - a_) / .0006) ** 2) * smooth(.1, .25, u) * smooth(.9, .75, u); p.h[w] += e * .0007; p.var[w] += e * .2
            from wg_tex import fbm; f = fbm(P[g], 95, 3, 4); p.h[g] += -np.abs(f) ** .7 * .0010 * (1 - .4 * back[g])                                     # soft wrinkles in used leather
            p.leather(p.of('glove', 'hem'), 1.0, 1.); p.leather(p.of('strap', 'tab', 'pad'), .8, .8); k = p.of('pad'); p.h[k] += np.sin(P[k, 0] * 2 * math.pi / .0042) * .00012
            w = p.of('strap', 'tab'); st = np.abs(np.abs(P[w, 0] + .0135) - .0072); u = (np.arctan2(P[w, 2], P[w, 1]) * .031 / .0032) % 1; e = np.exp(-(st / .0005) ** 2) * smooth(.1, .25, u) * smooth(.9, .75, u); p.h[w] += e * .0006; p.var[w] += e * .3
            w = p.of('glove', 'pad', 'strap', 'tab', 'hem'); p.var[w] += np.clip(p.wear[w], -.2, .35) * .55; p.gloss[w] += np.clip(p.wear[w], 0, .3) * .5
            w = p.of('metal'); p.var[w] += .22 + fbm(P[w], 300, 2, 3) * .08
            k = p.of('skin')
            if k.any():
                p.skin(k, 1.3)
                for f in FINGERS:
                    j = s.J[f]; up = s.side(f)
                    for q in (1, 2): x = unit(j[q + 1] - j[q]); w = k & (np.linalg.norm(P - j[q], axis=1) < .018); t = (P[w] - j[q]) @ x + noise_(P[w]) * .0010; red = np.exp(-(t / .007) ** 2); [p.h.__setitem__(np.nonzero(w)[0], p.h[w] - np.exp(-((t - o) / .00065) ** 2) * .00034 * red) for o in (-.0052, -.0033, -.0012, .0012, .0033, .0052)]; p.mask[w] = p.mask[w] * (1 - .20 * red[:, None]) + np.array(A) * .20 * red[:, None]
                    w = k & (np.linalg.norm(P - j[3], axis=1) < .020); r = np.exp(-(np.linalg.norm(P[w] - j[3], axis=1) / .013) ** 2)[:, None] * .22; p.mask[w] = p.mask[w] * (1 - r) + np.array(A) * r
                p.var[k] += .02
        from wg_tex import noise; noise_ = lambda q: noise(q, 260, 2); return go

def merge(parts):
    V, F, N, K, W, b = [], [], [], [], [], 0
    for p in parts: V.append(p[0]); F += [tuple(int(i) + b for i in f) for f in p[1]]; N.append(p[2]); K.append(p[3]); W.append(p[4]); b += len(p[0])
    return np.vstack(V), F, np.vstack(N), np.vstack(K), np.vstack(W)


def occlusion(V, N, F, reach=.022, rays=32, strength=.62):
    tree = BVHTree.FromPolygons([tuple(v) for v in V], F); r = np.random.RandomState(1); R = r.randn(rays, 3); R /= np.linalg.norm(R, axis=1, keepdims=True); o = np.ones(len(V))
    for i in range(len(V)):
        h = w = 0
        for d in R:
            c = d @ N[i]
            if c < 0: d, c = -d, -c
            hit = tree.ray_cast(Vector(V[i] + N[i] * .0009), Vector(d), reach); w += c
            if hit[0]: h += c * (1 - hit[3] / reach)
        o[i] = 1 - strength * h / max(w, 1e-6)
    return o


# ---------------------------------------------------------------- fitting hands to things
class Solid:
    """Something to hold, as a distance field."""
    def __init__(s, V, F): s.V = np.asarray(V, float); s.F = [tuple(map(int, f)) for f in F]; s.tree = BVHTree.FromPolygons([tuple(v) for v in s.V], s.F)
    def dist(s, p):
        co, n, _, d = s.tree.find_nearest(Vector(p))
        if co is None: return 1.
        return d if (Vector(p) - co) @ n >= 0 else -d


def fit(hand, solid, place, pose, limits=None, fingers=('middle', 'ring', 'pinky'), press=.86):
    """Curls fingers round a solid, joint by joint, until skin meets surface. place(p) takes hand space to the solid's space."""
    limits = limits or (92, 105, 62); pose = {k: list(v) for k, v in pose.items()}; rad = {f: [r + .0014 for r in hand.rad[f]] for f in FINGERS}
    for f in fingers:
        p = pose.setdefault(f, [0, 0, 0, 0, 0]); p += [0] * (5 - len(p))
        for k in range(3):
            start = p[k]
            for b in np.arange(start, limits[k] + .1, 1.5):
                p[k] = float(b); fr = hand.frames(pose); hit = False
                for q in range(k, 3):                                                          # whatever moves must not pass through
                    R, at = fr[f, q]; L = hand.J[f][q + 1] - hand.J[f][q]
                    for t in ((.35, .6, .85) if q == k else (.3, .7)):
                        if solid.dist(place(at + R @ (L * t))) < rad[f][q] * press: hit = True
                if hit: p[k] = float(max(start, b - 1.5)); break
    return pose


def reach(hand, solid, place, pose, finger, target, spans, r=.0085, rounds=3, seed=0, pad=.0075, tip=.72):
    """Searches a finger's angles so its pad rests on a target point without cutting through the solid."""
    rs = np.random.RandomState(seed); target = np.asarray(target, float); lo, hi = np.array(spans, float).T; best = None; score = 1e9; mid = (lo + hi) / 2; wide = (hi - lo) / 2
    for rd in range(rounds):
        for i in range(700 if rd == 0 else 350):
            x = np.clip(mid + (rs.rand(5) * 2 - 1) * wide, lo, hi); q = dict(pose); q[finger] = list(x); fr = hand.frames(q); R, at = fr[finger, 2]; L = hand.J[finger][3] - hand.J[finger][2]; bend = R @ np.cross(hand.hinge[finger, 2], unit(L)); p = place(at + R @ (L * tip) + bend * pad); e = np.linalg.norm(p - target) * 100
            for k in range(3):
                Rk, a = fr[finger, k]; Lk = hand.J[finger][k + 1] - hand.J[finger][k]
                for t in (.25, .55, .85): e += max(0, r * .9 - solid.dist(place(a + Rk @ (Lk * t)))) * 260
            e += np.abs(x - np.clip(x, 0, 95)).sum() * .002
            if e < score: score, best = e, x
        mid, wide = best, wide * .35
    q = {k: list(v) for k, v in pose.items()}; q[finger] = [round(float(v), 1) for v in best]; return q, score
