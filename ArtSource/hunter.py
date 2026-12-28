"""Modular hunter: Body / Legs / Hands / Head / Hat / Gear parts on one humanoid skeleton (1.8 m).

The body, heads and hands start from Blender Studio's CC0 stylised base meshes; the clothes are cut from them, simulated so they
fold like cloth, then dressed with collars, pockets, straps and boots. wg_tex.py paints the fine relief.
Usage: blender -b -P hunter.py -- <out.fbx> <texture folder> [preview prefix] [only=Body_Jacket,...]
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
from wg_sdf import reset, armature, apply_weights, set_colours, eyeball, export, shoot, spline, pal_mat
from wg_env import Build, R
import wg_tex as T, wg_cloth as K, hands as H
from wg_tex import Part, Line, smooth, fbm, noise
from wg_cloth import Mesh, patch, strip, round_, border, hit, m, unit, SH, EL, WR, HT, UP, DN
args = sys.argv[sys.argv.index('--') + 1:]; out, tex = args[:2]; prev = next((a for a in args[2:] if not a.startswith('only=')), None); only = next((a[5:].split(',') for a in args if a.startswith('only=')), None); CACHE = os.environ.get('WG_CACHE')
want = lambda n: not only or n in only
A, B, C, D = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0); METAL = .90
reset()
HP, KN, AN, TO = (.087, .0, .90), (.088, -.008, .490), (.099, .012, .10), (.112, -.135, .035)
bones = [('root', None, (0, 0, 0), (0, 0, .15)), ('hips', 'root', (0, -.02, .92), (0, -.03, 1.04)), ('spine', 'hips', (0, -.03, 1.04), (0, -.025, 1.20)), ('chest', 'spine', (0, -.025, 1.20), (0, .015, 1.43)), ('neck', 'chest', (0, .015, 1.43), (0, -.005, 1.525)), ('head', 'neck', (0, -.005, 1.525), (0, -.005, 1.80)), ('lids', 'head', (0, -.0843, 1.630), (0, -.0843, 1.680))]
for s, n in ((1, 'L'), (-1, 'R')):
    bones += [(f'arm.{n}', 'chest', m(SH, s), m(EL, s)), (f'fore.{n}', f'arm.{n}', m(EL, s), m(WR, s)), (f'hand.{n}', f'fore.{n}', m(WR, s), m(HT, s)), (f'thigh.{n}', 'hips', m(HP, s), m(KN, s)), (f'shin.{n}', f'thigh.{n}', m(KN, s), m(AN, s)), (f'foot.{n}', f'shin.{n}', m(AN, s), m(TO, s))]
core = [b[0] for b in bones if b[0] not in ('root', 'lids')]
# hands: a proper finger skeleton, placed along each arm (hand axes: along the fingers, out of the palm, towards the thumb)
hand = H.Hand(); HF = {}
for s, n in ((1, 'L'), (-1, 'R')):
    a = unit(np.array(m(HT, s)) - m(WR, s)); c = unit(np.array((0, -1., 0)) + a * a[1]); HF[n] = (np.array(m(WR, s)), np.stack([a, np.cross(a, c) if s > 0 else np.cross(c, a), c], 1)); at = lambda p: tuple(HF[n][0] + HF[n][1] @ p)
    for f in H.FINGERS: bones += [(f'{f}{k + 1}.{n}', f'{f}{k}.{n}' if k else f'hand.{n}', at(hand.J[f][k]), at(hand.J[f][k + 1])) for k in range(3)]
names = [b[0] for b in bones]; arm = armature('HunterRig', bones); body = K.person(); skin = body.tree(); BW = K.heat(body, arm, names); parts = {}
cache = lambda n: CACHE and os.path.join(CACHE, n + '.npz')
def rig(P, F=None, soft=2): return K.take(body, BW, P, soft, F)
def bone(*w): r = np.zeros(len(names)); [r.__setitem__(names.index(n), v) for n, v in w]; return lambda n: np.tile(r, (n, 1))
def put(p, b, w, tag, mask, gloss, dense=1.): p.add(b.V, b.F, w if isinstance(w, str) else w(len(b.V)), tag, mask, gloss, N=b.N, dense=dense)
def cap(o, up, r=.0072): b = Build(5); u = unit(up); e = unit(np.cross(u, (0, 0, 1) if abs(u[2]) < .9 else (1, 0, 0))); b.lathe([(r, -.002), (r, .0012), (r * .86, .0024), (r * .62, .0019), (r * .5, .0026), (0, .0028)], o, (1, 1, 1), seg=12, rot=np.stack([e, np.cross(u, e), u], 1), a=0); return b


# ================================================================ jacket
def jacket():
    g = body.cut([t in (K.CHEST, K.ARMPIT, K.UPPER, K.FORE) for t in body.tag]); low = min((l for l in g.loops() if len(l) > 30), key=lambda l: g.V[l, 2].mean()); c = g.V[low]; ang = np.arctan2(c[:, 0], -(c[:, 1] + .045)); V, F, tag, ring, n = g.V, list(g.F), list(g.tag), low, len(low)
    for z, rx, ry, cy in ((1.018, .142, .118, -.043), (.988, .150, .125, -.038), (.958, .163, .136, -.032), (.928, .176, .147, -.027), (.898, .187, .155, -.024), (.868, .196, .161, -.022)): new = [len(V) + i for i in range(n)]; V = np.vstack([V, np.stack([np.sin(ang) * rx, cy - np.cos(ang) * ry, np.full(n, z)], 1)]); F += [(ring[(i + 1) % n], ring[i], new[i], new[(i + 1) % n]) for i in range(n)]; tag += [K.HIPS] * n; ring = new
    k = len(g.F); g = Mesh(V, F, tag); f = g.F[k]; ok = np.cross(V[f[2]] - V[f[0]], V[f[3]] - V[f[1]]) @ (V[f[0]] - (0, -.03, V[f[0]][2])) > 0; g.F = [q if i < k or ok else q[::-1] for i, q in enumerate(g.F)]
    rim = np.zeros(len(V)); rim[[i for l in g.loops() for i in l]] = 1; g.relax(16, .5, rim); x = np.abs(g.V[:, 0]); on = smooth(.17, .24, x); g.V = g.V + g.N * (.024 - .004 * on)[:, None]; g.relax(4, .4, rim)
    z = g.V[:, 2]; w = smooth(1.27, 1.17, z) * smooth(.94, 1.0, z) * (1 - on); q = np.stack([g.V[:, 0], g.V[:, 1] + .036], 1); r = np.linalg.norm(q / (.158, .140), axis=1); g.V[:, :2] += q * (np.maximum(1 / np.maximum(r, 1e-6), 1) - 1)[:, None] * w[:, None]; g.relax(5, .5, rim)      # straight at the waist, not moulded
    g = g.fine(1); P = g.V + g.N * (noise(g.V, 14, 3) * .0035)[:, None]; mir = np.where(P[:, :1] < 0, -1, 1) * np.array((1, 0, 0)) + np.array((0, 1, 1)); on = smooth(.19, .24, np.abs(P[:, 0])); Q = P * mir; lu = np.linalg.norm(EL - SH); ta, tb = np.clip((Q - SH) @ UP, 0, None), np.clip((Q - EL) @ DN, 0, None)
    rest = Q + (UP * (np.minimum(ta, lu) * .24)[:, None] + DN * (tb * .28)[:, None]) * on[:, None]; rest[:, 2] -= np.clip(1.38 - P[:, 2], 0, .38) * .16 * (1 - on); rest[:, :2] *= 1 + .03 * (1 - on)[:, None]; rest *= mir
    pin = np.zeros(len(P)); lo = g.loops(); [pin.__setitem__(l, 1) for l in lo if len(l) < 60]; pin[max(lo, key=lambda l: P[l, 2].mean())] = 1; pin = np.maximum(pin, np.where((np.abs(P[:, 2] - 1.002) < .016) & (on < .1), 1, 0)); pin = np.maximum(pin, smooth(1.40, 1.44, P[:, 2]) * .7); g.V = P
    g = K.simulate('jacket', g, rest, pin, body, frames=45, bend=1.1, cache=cache('jacket')); return g.relax(3, .45, smooth(.05, 0, np.abs(np.abs(g.V[:, 0]) - .20)) * -.6 + .6)

def body_jacket():
    g = jacket(); tr = g.tree(); calm = Mesh(g.V.copy(), g.F).relax(22, .5); ct = (calm.tree(), tr); torso = g.cut([t not in (K.UPPER, K.FORE, K.ARMPIT) for t in g.tag]).tree(); p = Part('Body_Jacket', arm, names); W = rig(g.V, g.F, 3); fw = np.array((0, -1., 0)); UPZ = np.array((0, 0, 1.)); near = lambda V: near_w(g, W, tr, V)
    lo = g.loops(); neck = max(lo, key=lambda l: g.V[l, 2].mean()); hem = min(lo, key=lambda l: g.V[l, 2].mean() + (9 if len(l) < 60 else 0)); dense = 1.0
    lean = g.slim(.52); sleeve = np.array([t in (K.UPPER, K.FORE) for t in lean.tag]); lw = near(lean.V)
    for keep, tag, d in ((~sleeve, 'cloth', 1.), (sleeve, 'sleeve', 1.9)): F = [f for f, k in zip(lean.F, keep) if k]; u = np.unique(np.concatenate([np.array(f) for f in F])); re = {int(a): i for i, a in enumerate(u)}; p.add(lean.V[u], [[re[i] for i in f] for f in F], lw[u], tag, A, .16, N=lean.src[u], dense=d)
    front = lambda x, z: hit(tr, np.array((x, -.10, z)), fw, .12)[0]; back = lambda x, z: hit(tr, np.array((x, .10, z)), -fw, .14)[0]
    # hem folded under, then the front: a placket with snaps
    q = g.V[hem]; N = q - q.mean(0); N[:, 2] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True); V, F, w = hand.hem(q, N, W[hem], .0035, 2.2); p.add(V, F, w, 'hem', A, .16)
    zs = np.linspace(1.412, .872, 44); path = np.array([front(.004, z) for z in zs]); V, F = strip(tr, path, (1, 0, 0), fw, .0215, .0042); p.add(V, F, near(V), 'placket', A, .16)
    for z in (1.375, 1.300, 1.225, 1.150, 1.075, .945): o, n = hit(tr, np.array((.004, -.1, z)), fw, .12); b = cap(o + n * .0045, n, .0068); p.add(b.V, b.F, near(b.V), 'metal', C, METAL, N=b.N)
    # pockets with flaps on the chest, slanted a little
    for s in (1, -1):
        x = unit((1, 0, -.10 * s)); y = unit(np.cross(fw, x)); y = y if y[2] > 0 else -y; o = hit(ct, np.array((s * .088, -.1, 1.262)), fw, .3)[0] + fw * .012; V, F = patch(ct, o, x, y, fw, .047, .056, .0085, e=6, lift=.0015); p.add(V, F, near(V), 'pocket', A, .16); on_ = (Mesh(V, F).tree(), *ct)
        V, F = strip(on_, [o + y * t for t in np.linspace(.045, -.047, 9)], x, fw, .012, .0030, lift=.0006, smooth_=2); p.add(V, F, near(V), 'pocket', A, .16)
        fl = o + y * .040; V, F = patch(on_, fl, x, y, fw, .0485, .0225, .0050, e=7, lift=.0030, stiff=.35); p.add(V, F, near(V), 'flap', A, .16)
        c, n = hit(Mesh(V, F).tree(), fl - y * .009, fw, .06); b = cap(c, n, .0062); p.add(b.V, b.F, near(b.V), 'metal', C, METAL, N=b.N)
        # loops on the shoulders
        a_, b_ = np.array((s * .172, .022, 1.5)), np.array((s * .088, .024, 1.5)); V, F = strip(tr, [a_ + (b_ - a_) * t for t in np.linspace(0, 1, 12)], (0, 1, 0), UPZ, np.r_[np.full(10, .0165), .0145, .008], .0036, lift=.0005); p.add(V, F, near(V), 'flap', A, .16); c, n = hit(Mesh(V, F).tree(), b_ + (s * .013, 0, 0), UPZ, .2); b = cap(c, n, .0060); p.add(b.V, b.F, near(b.V), 'metal', C, METAL, N=b.N)
        # suede elbows and a turned-back cuff with its tab
        bk = unit(np.array((s * .35, .93, .15))); e = np.array(m(EL, s)) + bk * .06; ax = unit(np.array(m(unit(UP + DN), s))); V, F = patch(tr, e, ax, np.cross(ax, bk), bk, .064, .041, .0026, e=2.6, seg=32, lift=.0034); p.add(V, F, near(V), 'suede', (.30, 0, 0), .10, dense=1.6)
        cuff(p, tr, s)
    collar(p, g, tr, neck, near); scarf(p); belt(p, torso, near)
    def paint(q):
        P = q.P; cl = q.of('cloth', 'sleeve'); any_ = q.of('cloth', 'sleeve', 'placket', 'pocket', 'flap', 'hem', 'cuff', 'collar'); z, x = P[:, 2], P[:, 0]; bkS = q.N[:, 1] > .1
        for l in border(g, (K.CHEST,), (K.ARMPIT,)) + []: q.seam(l, cl, .0012, .0022, stitch=(.0042, .0072), gap=.0052)
        for s in (1, -1):
            q.seam([hit(tr, np.array((s * .3, -.03, z_)), np.array((s, 0, 0)), .3)[0] for z_ in np.linspace(.875, 1.24, 30)], cl, .0010, .0020, stitch=(.0040,), gap=.0052)                          # side seam
            arm_ = [np.array(m(SH, s)) + (np.array(m(EL, s)) - m(SH, s)) * t for t in np.linspace(.35, 1, 12)] + [np.array(m(EL, s)) + (np.array(m(WR, s)) - m(EL, s)) * t for t in np.linspace(.08, .95, 14)]; dn = unit((-s * .75, .5, -.45)); q.seam([hit(tr, a + dn * .05, dn, .1)[0] for a in arm_], cl, .0010, .0020, stitch=(.0040,), gap=.0052)
            q.seam([front(s * x_, 1.352 - .10 * x_) for x_ in np.linspace(.02, .165, 22)], cl & (q.N[:, 1] < 0), .0011, .0021, stitch=(.0040, .0068), gap=.0052)                                          # yoke
            q.seam([front(s * (.045 + .035 * t), 1.20 - .19 * t) for t in np.linspace(0, 1, 20)], cl & (q.N[:, 1] < 0) & (np.abs(x) < .13), .0008, .0018, stitch=(.0036,), gap=.0052)
        q.seam([back(x_, 1.335 + .9 * x_ * x_) for x_ in np.linspace(-.165, .165, 44)], cl & bkS, .0012, .0022, stitch=(.0042, .0072), gap=.0052); q.seam([back(0, z_) for z_ in np.linspace(1.33, .875, 50)], cl & bkS, .0010, .0020, stitch=(.0040,), gap=.0052)
        w = cl & (z < .905); d = z[w] - .884; q.h[w] += np.exp(-(d / .0011) ** 2) * -.0004; u = (np.arctan2(x[w], -P[w, 1]) * .19 / .0052) % 1; e = np.exp(-(d / .0007) ** 2) * smooth(.1, .25, u) * smooth(.9, .75, u); q.h[w] += e * .0009; q.var[w] += e * .2
        w = q.of('placket'); e_ = np.abs(np.abs(x[w] - .004) - .0165); u = (z[w] / .0052) % 1; e = np.exp(-(e_ / .0007) ** 2) * smooth(.1, .25, u) * smooth(.9, .75, u); q.h[w] += e * .0009 - np.exp(-(e_ / .0015) ** 2) * .0003; q.var[w] += e * .2
        rimstitch(q, ('pocket', 'flap', 'suede', 'collar'), .0052)
        fold = fbm(P, 24, 3, 40); q.h[cl] -= (np.abs(fold[cl]) ** .8) * .0030; fine = fbm(P[cl] * (1, 1, 1.6), 85, 2, 41); q.h[cl] -= np.abs(fine) * .0007                                                                        # creases smaller than the simulation can show
        q.cloth(any_, q.uv, .0016, 1.1); w = q.of('suede'); q.var[w] += fbm(P[w], 60, 4, 6) * .22; q.h[w] += noise(P[w], 1500, 3) * .00012
        w = q.of('scarf'); q.cloth(w, q.uv, .0024, 1.3, twill=False); sc = (np.sin(q.uv[w, 0] * 2 * math.pi / .030) > .72) | (np.sin(q.uv[w, 1] * 2 * math.pi / .030) > .72); q.var[w] += np.where(sc, .20, 0) - .03
        w = q.of('leather', 'strap'); q.leather(w, 1.2, 1.1); q.cloth(q.of('can'), q.uv, .0030, 1.6, twill=False); rimstitch(q, ('leather', 'strap'), .0042)
        w = q.of('metal'); q.var[w] += fbm(P[w], 120, 3, 5) * .22; q.wear *= 1
        w = ~q.of('metal'); q.var[w] += np.clip(q.wear[w], -.3, .4) * .45; q.ao[w] *= 1 + np.clip(q.wear[w], -.35, 0) * .9; q.var[any_] -= smooth(1.0, .87, z[any_]) * .05 + smooth(0, -.6, q.N[any_, 2]) * .03
    global JACKET; JACKET = p; parts['Body_Jacket'] = p.build(2048, paint, tex, ao_reach=(.02, .09), others=[(body.V, body.F)]); return g

def near_w(g, W, tr, V):
    o = np.zeros((len(V), W.shape[1]))
    for i, v in enumerate(V): co, _, f, _ = tr.find_nearest(Vector(v)); q = list(g.F[f]); w = 1 / (np.linalg.norm(g.V[q] - np.array(co), axis=1) + 1e-5); o[i] = (W[q] * w[:, None]).sum(0) / w.sum()
    return o
def rimstitch(q, tags, gap, inset=.0042):
    """A row of thread just inside the outline of patches: outlines are where relief starts, so it follows the distance to a piece's own open edge."""
    for k, t in enumerate(q.tags):
        if t not in tags: continue
        w = np.nonzero(q.piece == k)[0]
        if len(w) < 50 or k not in q.rims: continue
        L = Line(q.rims[k], step=.001, closed=True); ix, d, s = L.near(q.P[w], inset * 2.2); u = (s / gap) % 1; e = np.exp(-((d - inset) / .0007) ** 2) * smooth(.1, .25, u) * smooth(.9, .75, u); j = w[ix]; q.h[j] += e * .0008 - np.exp(-((d - inset) / .0016) ** 2) * .0003; q.var[j] += e * .2; q.ao[j] *= 1 - .2 * np.exp(-((d - inset) / .0018) ** 2) * (1 - e)

def cuff(p, tr, s):
    n = 'L' if s > 0 else 'R'; o = np.array(m(WR, s)); d = np.array(m(DN, s)); e = unit(np.cross(d, (0, 1, 0))); f = np.cross(d, e); prof = ((-.062, .0405), (-.063, .0440), (-.058, .0462), (-.030, .0465), (-.016, .0478), (-.0125, .0465), (-.0130, .0432), (-.030, .0405), (-.050, .0370)); seg = 40; V = []
    for j in range(seg): t = 2 * math.pi * j / seg; r = e * math.cos(t) * 1.02 + f * math.sin(t) * 1.10; V += [o + d * a + r * (b + .0009 * math.sin(3 * t + a * 60) + .0006 * math.sin(7 * t)) for a, b in prof]
    k = len(prof); V = np.array(V); F = [(j * k + i, j * k + i + 1, ((j + 1) % seg) * k + i + 1, ((j + 1) % seg) * k + i) for j in range(seg) for i in range(k - 1)]; q = F[1]; F = F if np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]) @ (V[q[0]] - o - d * ((V[q[0]] - o) @ d)) > 0 else [q[::-1] for q in F]; p.add(V, F, f'fore.{n}', 'cuff', A, .16, dense=2.)
    c = Mesh(V, F).tree(); up = unit((s * .75, -.45, .5)); up = unit(up - d * (up @ d)); sd = np.cross(d, up); path = [o + d * -.038 + (up * math.cos(t) + sd * math.sin(t)) * .06 for t in np.linspace(-.75, .75, 14)]; V, F = strip(c, path, d, [unit(q - o - d * -.038) for q in path], .0115, .0034, lift=.0004); p.add(V, F, f'fore.{n}', 'flap', A, .16, dense=1.8); q, nn = hit(Mesh(V, F).tree(), path[2], unit(path[2] - o - d * -.038), .05); b = cap(q, nn, .0062); put(p, b, f'fore.{n}', 'metal', C, METAL, 1.6)

def collar(p, g, tr, neck, near):
    """Stands up at the back, folds over and ends in two points at the front."""
    q = g.V[neck]; c = np.array((0, .012, 0)); a = np.arctan2(q[:, 0], q[:, 1] - c[1]); o = np.argsort(a); a, q = a[o], q[o]; n = 56; V = []; at = lambda t: np.array([np.interp(t, a, q[:, k], period=2 * math.pi) for k in range(3)])
    prof = ((.0015, -.012, 0), (.000, .004, 0), (-.0035, .016, 0), (-.0050, .027, 0), (-.0030, .034, .1), (.0035, .037, .3), (.0100, .033, .5), (.0170, .020, .7), (.0230, .005, .9), (.0262, -.006, 1), (.0230, -.0075, 1), (.0190, .003, .9), (.0100, .020, .5))
    for i in range(n + 1):
        u = i / n * 2 - 1; t = u * 2.92; b = at(t); r = unit(np.array((b[0], b[1] - c[1], 0))); fr = abs(u); tip = smooth(.62, 1, fr); side = np.array((np.sign(u), 0, 0))
        for out_, up_, k in prof: V.append(b + r * (out_ * (1 + .35 * tip) + .002) + np.array((0, 0, 1)) * (up_ * (1 - .18 * tip) - .030 * tip * k * k) + side * (.016 * tip * k) + np.array((0, -.006, 0)) * tip * k)
    m_ = len(prof); V = np.array(V); F = [(i * m_ + k, i * m_ + k + 1, (i + 1) * m_ + k + 1, (i + 1) * m_ + k) for i in range(n) for k in range(m_ - 1)] + [tuple(range(m_)), tuple(range(n * m_, (n + 1) * m_))[::-1]]; f = F[n // 2 * (m_ - 1) + 7]; F = F if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ np.array((0, 1, 0)) > 0 else [f[::-1] for f in F]
    p.add(V, F, near(V) * .75 + bone(('neck', .25))(len(V)), 'collar', A, .16, dense=1.1)

def scarf(p):
    """A bandana wound round the neck, knotted at the front."""
    n, k = 56, 22; V = []; rs = np.random.RandomState(4); ph = rs.rand(6) * 6
    for i in range(n):
        t = 2 * math.pi * i / n; d = np.array((math.sin(t), -math.cos(t), 0)); f = .5 + .5 * math.cos(t); c = np.array((0, .006 - .008 * f, 1.470 - .022 * f)); r0 = .0835 + .004 * abs(math.cos(t))
        for j in range(k): a = 2 * math.pi * j / k; w = 1 + .16 * math.sin(3 * a + 2.0 * t + ph[0]) + .10 * math.sin(5 * a - 3 * t + ph[1]) + .06 * math.sin(8 * a + 5 * t + ph[2]); V.append(c + d * (r0 + math.cos(a) * .0165 * w) + np.array((0, 0, 1)) * math.sin(a) * (.031 + .007 * f) * w)
    F = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j) for i in range(n) for j in range(k)]; V = np.array(V); f = F[0]; F = F if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[f[0]] - V[:k].mean(0)) > 0 else [f[::-1] for f in F]; w = bone(('neck', .55), ('chest', .45)); p.add(V, F, w(len(V)), 'scarf', B, .10)
    def lump(P, r, fl, tw=0.): b = Build(9); b.tube(P, r, (1, 1, 1), seg=14, a=0); v = np.array(b.V); return v, b.F
    o = np.array((.004, -.108, 1.440)); v, f = lump([o + (0, .006, .020), o + (0, -.004, .012), o + (0, -.007, 0), o + (0, -.003, -.012), o + (0, .006, -.018)], [.010, .0185, .0215, .0175, .008], 1); v[:, 1] = o[1] + (v[:, 1] - o[1]) * .75; p.add(v, f, w(len(v)), 'scarf', B, .10)
    for s, L in ((1, .070), (-1, .082)):                                      # the two loose ends
        P = np.array([o + (s * .008, -.003, -.010), o + (s * .020, -.010, -.028), o + (s * .028, -.008, -.050), o + (s * .034, -.002, -.010 - L)]); P = np.array(spline(P, 4)); wd = np.interp(np.linspace(0, 1, len(P)), (0, .3, .8, 1), (.007, .016, .021, .004)); v, f = strip(None, P, unit((1, 0, .35 * s)), unit((0, -1, .1)), wd, .0034, prof=((-1, 0), (-.8, .9), (-.35, .35), (0, 1.3), (.4, .5), (.8, 1.1), (1, 0), (.5, -.8), (-.5, -.8), (-1, 0)), smooth_=0); p.add(v, f, bone(('chest', .8), ('neck', .2))(len(v)), 'scarf', B, .10)

def belt(p, tr, near):
    P, U = round_(tr, 1.002, 72, (0, -.036)); V, F = strip(tr, P, (0, 0, 1), U, .0215, .0048, closed=True, lift=.0010, smooth_=6); w = lambda n: bone(('hips', .55), ('spine', .45))(n); p.add(V, F, w(len(V)), 'leather', D, .36, dense=1.1); bt = Mesh(V, F).tree(); fw = np.array((0, -1., 0))
    o, n = hit(bt, np.array((.004, -.2, 1.002)), fw, .2); b = Build(6); X = np.stack([unit((1, 0, 0)), n, np.cross(unit((1, 0, 0)), n)], 1)                               # a square brass buckle with its prong
    for c, h in (((-.026, .004, 0), (.0042, .0034, .0290)), ((.026, .004, 0), (.0042, .0034, .0290)), ((0, .004, .0252), (.0300, .0034, .0042)), ((0, .004, -.0252), (.0300, .0034, .0042)), ((.004, .0068, 0), (.0235, .0020, .0030))): b.box(o + X @ np.array(c), h, (1, 1, 1), X, bev=.0018, a=0)
    put(p, b, w, 'metal', C, METAL, 1.3)
    def box(c, h, u, tag, mask, gloss, bev, rot=0.):                         # something hanging on the belt: u points outwards
        u = unit(u); x = unit(np.cross((0, 0, 1), u)); z = np.cross(u, x); r = R(0, 0, 0) if not rot else np.eye(3); X = np.stack([x, u, z], 1); X = X @ np.array(((math.cos(rot), 0, -math.sin(rot)), (0, 1, 0), (math.sin(rot), 0, math.cos(rot)))); V, F = rbox(h, bev); V, F = outward(c + V @ X.T, F); p.add(V, F, w(len(V)) if tag != 'hol' else bone(('hips', .8), ('thigh.R', .2))(len(V)), 'leather' if tag == 'hol' else tag, mask, gloss, dense=1.1); return X
    at = lambda deg, z=1.002, d=.0: (lambda u: (hit(bt, np.array((0, -.036, z)) + u * .25, u, .3)[0] + u * d, u))(np.array((math.sin(math.radians(deg)), -math.cos(math.radians(deg)), 0)))
    for deg in (38, 66):                                                       # two cartridge pouches on the left
        o, u = at(deg, .990, .015); X = box(o, (.030, .0165, .036), u, 'leather', D, .34, .009); f = o + np.array((0, 0, .022)) + u * .004; box(f, (.0325, .0175, .0165), u, 'leather', D, .34, .008); b = cap(f + u * .0175 - np.array((0, 0, .006)), u, .0062); put(p, b, w, 'metal', C, METAL)
    o, u = at(-78, .965, .020); box(o, (.031, .017, .062), u, 'hol', D, .34, .012, .06); box(o + (0, 0, -.075), (.024, .0145, .030), u, 'hol', D, .34, .011, .06); box(o + np.array((0, 0, .040)) + u * .005, (.0335, .0185, .026), u, 'hol', D, .34, .010, .06); b = cap(o + np.array((0, 0, .024)) + u * .0236, u, .0066); p.add(b.V, b.F, bone(('hips', .8), ('thigh.R', .2))(len(b.V)), 'metal', C, METAL, N=b.N)
    o, u = at(128, .955, .040); b = Build(7); z = np.array((0, 0, 1.)); x = np.cross(z, u); X = np.stack([x, u, z], 1); v, f = rbox((.050, .026, .060), .026, 6); v, f = outward(o + v @ X.T, f); p.add(v, f, w(len(v)), 'can', (.45, 0, 0), .12); b.lathe([(.014, .055), (.014, .068), (.0165, .069), (.0165, .083), (.013, .085), (0, .085)], o, (1, 1, 1), seg=20, a=0); put(p, b, w, 'metal', C, METAL)                  # a canteen in its cover
    v, f = strip(None, [o + z * (.062 * math.cos(t)) + x * (.052 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)], u, [z * math.cos(t) + x * math.sin(t) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)], .0085, .0030, closed=True, smooth_=0); p.add(v, f, w(len(v)), 'strap', D, .3)
    o, u = at(-128, .930, .012); box(o, (.018, .0085, .070), u, 'leather', D, .34, .007, .10); b = Build(8); z = unit(np.array((0, 0, 1.)) + np.cross((0, 0, 1), u) * .1); b.tube([o + z * .068, o + z * .080, o + z * .100, o + z * .122, o + z * .130], [.010, .012, .0105, .0125, .008], (1, 1, 1), seg=14, a=0); put(p, b, w, 'suede', (0, 0, .12), .3); b = Build(8); b.box(o + z * .071, (.024, .009, .004), (1, 1, 1), np.stack([np.cross((0, 0, 1), u), u, z], 1), bev=.002, a=0); put(p, b, w, 'metal', C, METAL)           # hunting knife

def outward(V, F):
    """A closed shape whose faces look outwards, also after it was mirrored."""
    c = V.mean(0); vol = sum(np.dot(V[f[0]] - c, np.cross(V[f[i]] - c, V[f[i + 1]] - c)) for f in F for i in range(1, len(f) - 1)); return V, (F if vol > 0 else [f[::-1] for f in F])
def rbox(h, r, seg=4):
    """A box with properly rounded edges."""
    h = np.array(h, float); r = min(r, h.min() * .98); n = seg; pts = []; ang = np.linspace(-math.pi / 2, math.pi / 2, 2 * n); th = np.linspace(0, 2 * math.pi, 4 * (n + 1), endpoint=False); V = []; k = 4 * n
    ts = [q * math.pi / 2 + e for q in range(4) for e in np.linspace(0, math.pi / 2, n)]
    for i, a in enumerate(ang):
        sz = 1 if i >= n else -1
        for t in ts: q = int(t / (math.pi / 2) - 1e-9) if t > 0 else 0; q = min([q_ for q_ in range(4) if any(abs(t - (q_ * math.pi / 2 + e)) < 1e-9 for e in np.linspace(0, math.pi / 2, n))], key=lambda q_: 0); V.append((t, a, sz))
    P = []; cx = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    for i, a in enumerate(ang):
        sz = 1 if i >= n else -1; e = np.linspace(0, math.pi / 2, n) if sz > 0 else np.linspace(-math.pi / 2, 0, n); a = e[i - n if sz > 0 else i]
        for q in range(4):
            for f in np.linspace(0, math.pi / 2, n): t = q * math.pi / 2 + f; P.append(((h[0] - r) * cx[q][0] + r * math.cos(a) * math.cos(t), (h[1] - r) * cx[q][1] + r * math.cos(a) * math.sin(t), (h[2] - r) * sz + r * math.sin(a)))
    P.append((0, 0, -h[2])); P.append((0, 0, h[2])); rows = 2 * n; F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(rows - 1) for j in range(k)] + [(len(P) - 2, (j + 1) % k, j) for j in range(k)] + [(len(P) - 1, (rows - 1) * k + j, (rows - 1) * k + (j + 1) % k) for j in range(k)]; return np.array(P), F

# ================================================================ trousers and boots
def trousers():
    keep = [t in (K.HIPS, K.THIGH, K.SHIN) and body.V[list(f), 2].mean() > .235 for f, t in zip(body.F, body.tag)]; g = body.cut(keep); rim = np.zeros(len(g.V)); lo = g.loops(); rim[[i for l in lo for i in l]] = 1; g.relax(10, .5, rim); lg = smooth(.86, .74, g.V[:, 2]) * smooth(.24, .34, g.V[:, 2]); g.V = g.V + g.N * (.019 + .009 * lg)[:, None]; g.relax(6, .5, rim); cx = np.sign(g.V[:, 0]) * .092; q = np.stack([g.V[:, 0] - cx, g.V[:, 1] + .004], 1); r = np.linalg.norm(q, axis=1); w = smooth(.66, .56, g.V[:, 2]) * smooth(.26, .32, g.V[:, 2]); g.V[:, :2] += q * (np.maximum(.078 / np.maximum(r, 1e-6), 1) - 1)[:, None] * w[:, None]; g.relax(4, .5, rim); g = g.fine(1) if len(g.V) < 4500 else g
    z = g.V[:, 2]; a = np.arctan2(g.V[:, 0] - np.sign(g.V[:, 0]) * .092, g.V[:, 1]); P = g.V + g.N * ((noise(g.V, 13, 5) * .004 + .0050 * np.sin(z * 98 + 2.2 * np.sin(a + 1) + noise(g.V, 11, 8) * 7) * smooth(.80, .66, z) * smooth(.26, .32, z)))[:, None]; z = P[:, 2]; rest = P.copy(); rest[:, 2] -= np.clip(.86 - z, 0, .6) * .30; c = np.sign(P[:, 0]) * .09; leg = smooth(.84, .76, z); rest[:, 0] += (P[:, 0] - c) * .05 * leg; rest[:, 1] += (P[:, 1] + .0) * .05 * leg; pin = np.where(z > .97, 1, 0) * 1.; [pin.__setitem__(l, 1) for l in g.loops()]; pin = np.maximum(pin, smooth(.275, .255, z)); g.V = P
    return K.simulate('trousers', g, rest, pin, body, frames=60, bend=1.6, gap=.003, cache=cache('trousers')).relax(2, .4)

def boots():
    """Both boots: the foot smoothed into a boot, with a sole, tongue, laces and a padded top."""
    keep = [(t in (K.SHIN, K.ANKLE) or t in K.FOOT) and body.V[list(f), 2].mean() < .285 for f, t in zip(body.F, body.tag)]; g = body.cut(keep); g = g.cut([g.V[list(f), 0].mean() > 0 for f in g.F]); rim = np.zeros(len(g.V)); top = g.loops()[0]; rim[top] = 1; z = g.V[:, 2]; toe = smooth(-.06, -.12, g.V[:, 1]); g.relax(70, .5, np.maximum(rim, 1 - toe * .97)); g.relax(8, .5, rim); g.V = g.V + g.N * (.0125 + .004 * smooth(.10, .24, z))[:, None]
    y = g.V[:, 1]; tip = smooth(-.10, -.17, y); g.V[:, 2] += tip * .006; g.V[:, 2] = np.maximum(g.V[:, 2], .020); g.V[:, 1] -= tip * .014; g.V = g.V + g.N * (.0075 * smooth(-.06, -.12, y))[:, None]; g.relax(3, .4, rim); g.V[:, 2] = np.maximum(g.V[:, 2], .022); return g, top

def legs():
    g = trousers(); tr = g.tree(); W = rig(g.V, g.F, 3); near = lambda V: near_w(g, W, tr, V); p = Part('Legs_Boots', arm, names); lean = g.slim(.5); p.add(lean.V, lean.F, near(lean.V), 'cloth', A, .14, N=lean.src); ct = (Mesh(g.V.copy(), g.F).relax(18, .5).tree(), tr); fw = np.array((0, -1., 0))
    for s in (1, -1):
        x = np.array((1., 0, 0)); z = np.array((0, 0, 1.)); V, F = patch(ct, np.array((s * .088, -.1, .500)), x, z, fw, .058, .082, .0032, e=4.5, seg=32, lift=.0012); p.add(V, F, near(V), 'patch', B, .12)
        u = unit((s, -.12, 0)); xx = unit((.12 * s, 1, 0)); o = np.array((s * .20, -.005, .700)); V, F = patch(ct, o, xx, z, u, .050, .068, .0110, e=6, lift=.0012); p.add(V, F, near(V), 'pocket', A, .14); fl = o + z * .058; V, F = patch(ct, fl, xx, z, u, .054, .024, .0048, e=7, lift=.0125, prof=((.4, 1), (.8, 1), (.93, .95), (.99, .6), (1.01, -1.6))); p.add(V, F, near(V), 'flap', A, .14)
        for d in (-.030, .030): c, n = hit(Mesh(V, F).tree(), fl + xx * d - z * .009, u, .08); b = cap(c, n, .0062); p.add(b.V, b.F, near(b.V), 'metal', (0, 0, 1), METAL, N=b.N)
    b0, top = boots()
    for s, n in ((1, 'L'), (-1, 'R')):
        g2 = Mesh(b0.V * (s, 1, 1), b0.F if s > 0 else [f[::-1] for f in b0.F]); bt = g2.tree(); w = rig(b0.V * (s, 1, 1), g2.F, 2); bn = lambda V, g2=g2, w=w, bt=bt: near_w(g2, w, bt, V); p.add(g2.V, g2.F, w, 'boot', D, .40, N=g2.N, dense=1.15); sh = f'shin.{n}'
        q = g2.V[top]; N = q - q.mean(0); N[:, 2] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True); V, F, _ = hand.hem(q, N, np.zeros((len(q), 1)), .0085, 1.7, m=10, relax=3); p.add(V, F, bn(V), 'collar', (0, .35, 0), .30)
        # the sole follows the outline of the boot, with a heel and a groove round it
        k = 56; c = np.array((s * .104, -.045)); ol = []
        for i in range(k):                                                     # the real outline of the boot just above the ground
            t = 2 * math.pi * i / k; d = np.array((math.sin(t) * .42, -math.cos(t))); d /= np.linalg.norm(d); best = max(((np.array(h[0])[:2] - c) @ d for z_ in (.026, .034, .042) if (h := bt.ray_cast(Vector((*(c + d * .3), z_)), Vector((*-d, 0)), .4))[0] is not None), default=.05); ol.append(c + d * best)
        ol = np.array(ol)
        for _ in range(4): ol = ol * .5 + (np.roll(ol, 1, 0) + np.roll(ol, -1, 0)) * .25
        L = np.vstack([ol, ol[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; u = np.linspace(0, d[-1], k, endpoint=False); ol = np.stack([np.interp(u, d, L[:, j]) for j in (0, 1)], 1); tn = np.roll(ol, -1, 0) - np.roll(ol, 1, 0); nm = np.stack([tn[:, 1], -tn[:, 0]], 1); nm /= np.linalg.norm(nm, axis=1, keepdims=True); nm *= np.sign(((ol - c) * nm).sum(1).mean()); prof = ((-.012, .034), (.0035, .034), (.0062, .031), (.0062, .026), (.0040, .0245), (.0040, .0225), (.0066, .021), (.0060, .006), (.0030, 0), (-.030, 0)); lift = smooth(-.13, -.19, ol[:, 1]) * .010; arch = np.exp(-((ol[:, 1] + .025) / .022) ** 2) * .008
        V = np.vstack([np.c_[ol + nm * o, np.full(k, h) + lift * (1 if h > .01 else 1.0) + arch * (h < .01)] for o, h in prof]); F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(prof) - 1) for j in range(k)] + [tuple((len(prof) - 1) * k + j for j in range(k))]; f = F[4 * k]; F = F if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ np.r_[nm[f[0] % k], 0] > 0 else [f[::-1] for f in F]; p.add(V, F, f'foot.{n}', 'sole', (0, 0, .10), .22)
        # tongue, eyelets, laces crossed up the front, and a bow
        cx = lambda z: s * (.099 + (.105 - .099) * smooth(.12, .03, z)); up = lambda z: unit((0, -1, .25 + 1.1 * float(smooth(.15, .09, z)))); Z = np.linspace(.092, .272, 9); face = lambda x, z: hit(bt, np.array((cx(z) + x, -.02 - .075 * float(smooth(.15, .07, z)), z)) + up(z) * .06, up(z), .16)
        V, F = strip(bt, [face(0, z)[0] for z in np.linspace(.083, .300, 20)], (1, 0, 0), [up(z) for z in np.linspace(.083, .300, 20)], .0170, .0036, smooth_=4); p.add(V, F, bn(V), 'boot', (0, .30, 0), .30, dense=1.1); lb = Build(11); eb = Build(12); tie = []
        for i, z in enumerate(Z):
            for q_ in (1, -1): o, n_ = face(q_ * .0215, z); X = np.stack([np.array((1., 0, 0)), np.cross(n_, (1, 0, 0)), n_], 1); eb.lathe([(.0044, -.001), (.0042, .0016), (.0022, .0018), (0, .0008)], o, (1, 1, 1), seg=8, rot=X, a=0); tie.append((i, q_, o + n_ * .0022, n_))
        P_ = {(i, q_): (o, n_) for i, q_, o, n_ in tie}
        for i in range(8):
            for q_ in (1, -1): (o0, n0), (o1, n1) = P_[i, q_], P_[i + 1, -q_]; md = (o0 + o1) / 2 + unit(n0 + n1) * (.0062 if q_ > 0 else .0042); lb.tube(spline([o0, md, o1], 3), .0020, (1, 1, 1), seg=6, a=0)
        o = (P_[8, 1][0] + P_[8, -1][0]) / 2 + P_[8, 1][1] * .004; [lb.tube(spline([P_[8, q_][0], o, o + (q_ * .016, -.012, .012), o + (q_ * .030, -.013, .001), o + (q_ * .018, -.010, -.010), o], 4), .0020, (1, 1, 1), seg=6, a=0) for q_ in (1, -1)]; [lb.tube(spline([o, o + (q_ * .010, -.010, -.014), o + (q_ * .016, -.010, -.040)], 4), .0019, (1, 1, 1), seg=6, a=0) for q_ in (1, -1)]
        p.add(eb.V, eb.F, bn(eb.V), 'metal', C, METAL, N=eb.N); p.add(lb.V, lb.F, bn(lb.V), 'lace', (0, .85, 0), .1, N=lb.N); b = Build(13); o, n_ = face(0, .285); 
        P, U = [], []
        for t in np.linspace(0, 2 * math.pi, 36, endpoint=False): d = np.array((math.sin(t), -math.cos(t), 0)); h = bt.ray_cast(Vector((s * .099, .012, .245 - .010 * math.cos(t))), Vector(d), .2); P.append(np.array(h[0])); U.append(d)
        sd = np.array((s, 0, 0.)); h = bt.ray_cast(Vector((s * .099, .012, .20)), Vector(sd), .2); o = np.array(h[0]); V, F = patch(bt, o, (0, 1, 0), (0, 0, 1), sd, .030, .034, .0024, e=3.2, seg=22); p.add(V, F, bn(V), 'boot', (0, .25, 0), .32)                    # ankle guard
    def paint(q):
        P = q.P; cl = q.of('cloth'); every = q.of('cloth', 'pocket', 'flap'); z = P[:, 2]; tl = lambda *a: hit(tr, *a)[0]
        for s in (1, -1):
            for u in (np.array((s, 0, 0.)), np.array((-s, 0, 0.))): zs = np.linspace(.95 if u[0] * s > 0 else .78, .25, 60); q.seam([tl(np.array((s * .092 + u[0] * .08, .0, z_)), u, .14) for z_ in zs], cl, .0011, .0020, stitch=(.0040, .0066) if u[0] * s > 0 else (), gap=.0052)
        q.seam([tl(np.array((0, -.1, z_)), fw, .2) for z_ in np.linspace(.97, .84, 16)], cl & (q.N[:, 1] < 0), .0011, .0020, stitch=(.0040, .0066), gap=.0052); q.seam([tl(np.array((0, .1, z_)), -fw, .2) for z_ in np.linspace(.97, .84, 16)], cl & (q.N[:, 1] > 0), .0011, .0020, stitch=(.0040,), gap=.0052)
        f = fbm(P * (1, 1, 1.4), 26, 3, 50); q.h[cl] -= np.abs(f[cl]) ** .8 * .0030; f = fbm(P * (1, 1, 1.8), 90, 2, 51); q.h[every] -= np.abs(f[every]) * .0007; bh = cl & (q.N[:, 1] > .1); q.h[bh] -= np.exp(-((z[bh] - .47) / .05) ** 2) * (.5 + .5 * np.sin(z[bh] * 330 + noise(P[bh], 22, 4) * 3)) * .0016
        rimstitch(q, ('patch', 'pocket', 'flap'), .0052); q.cloth(every, q.uv, .0016, 1.1); w = q.of('patch'); q.leather(w, 1.3, .8); q.var[w] += fbm(P[w], 50, 3, 8) * .16; q.var[cl] -= smooth(.45, .24, z[cl]) * .10
        w = q.of('boot', 'collar'); q.leather(w, 1.2, 1.2); b_ = q.of('boot'); mudd = smooth(.13, .02, z + noise(P, 40, 3) * .03); q.var[w] += mudd[w] * .10; q.gloss[w] -= mudd[w] * .14
        for s in (1, -1):
            me_ = b_ & (P[:, 0] * s > 0); bt = Mesh(b0.V * (s, 1, 1), b0.F if s > 0 else [f[::-1] for f in b0.F]).tree(); pt = lambda p_, u: hit(bt, np.array(p_), unit(u), .12)[0]
            q.seam([pt((s * (.107 + .075 * math.cos(t)), -.105 - .030 * math.sin(t), .10), (0, -.35, 1)) for t in np.linspace(0, math.pi, 26)], me_, .0011, .0018, stitch=(.0034, .0058), gap=.0042)                      # toe cap
            q.seam([pt((s * .099 + .09 * math.sin(t), .012 + .09 * math.cos(t), .118 - .045 * math.cos(t) ** 2 + .02 * abs(math.sin(t))), (math.sin(t), math.cos(t), 0)) for t in np.linspace(-1.9, 1.9, 40)], me_, .0011, .0018, stitch=(.0034, .0058), gap=.0042); q.seam([pt((s * .099, .08, z_), (0, 1, 0)) for z_ in np.linspace(.04, .28, 24)], me_, .0010, .0018, stitch=(.0034,), gap=.0042)
            for k in (.0, .011, .022): w = np.nonzero(me_)[0]; d = np.abs(P[w, 1] + .085 - k + .4 * (P[w, 2] - .09) + noise(P[w], 60, 5) * .003); e = np.exp(-(d / .0016) ** 2) * smooth(.060, .085, z[w]) * smooth(.14, .11, z[w]); q.h[w] -= e * .0013; q.ao[w] *= 1 - e * .3               # where the toes bend
        w = q.of('sole'); q.h[w] += np.where((z[w] < .020) & (np.abs(q.N[w, 2]) < .5), np.sin(np.arctan2(P[w, 0] - np.sign(P[w, 0]) * .105, P[w, 1] + .04) * 60) * .0010, 0); q.var[w] += fbm(P[w], 60, 3, 7) * .2 + .10 * smooth(.02, 0, z[w])
        w = q.of('lace'); q.h[w] += np.sin(q.uv[w, 0] * 2500 + q.uv[w, 1] * 2500) * .0002; w = ~q.of('metal'); q.var[w] += np.clip(q.wear[w], -.3, .4) * .5; q.ao[w] *= 1 + np.clip(q.wear[w], -.35, 0) * .9; w = q.of('metal'); q.var[w] += fbm(P[w], 200, 2, 5) * .2
    parts['Legs_Boots'] = p.build(2048, paint, tex, ao_reach=(.02, .09), others=[], ao_size=512)
if want('Legs_Boots'): legs()


# ================================================================ heads
EYE = np.array((0, -.0843, 1.630)); HATLINE = lambda y: 1.698 - .12 * y
def lock(path, w, t, up, seg=6, prof=(.55, .9, 1, .92, .74, .42, .05)):
    """A tuft of hair: a flat, tapering blade that follows a path. Returns V, F and texture coordinates in metres (across, along)."""
    P = np.array(spline(path, 2)); n = len(P); k = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(prof)), prof); V, F, uv = [], [], []; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for i in range(n):
        d = unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); u = unit(np.asarray(up, float) - d * (np.asarray(up, float) @ d)); sd = np.cross(d, u)
        for j in range(seg): a = 2 * math.pi * j / seg; V.append(P[i] + sd * math.cos(a) * w * k[i] + u * (math.sin(a) * t * k[i] * (1 if math.sin(a) > 0 else .5)))
    for i in range(n - 1):
        for j in range(seg): F.append((i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j)); uv.append([(j * w * 6 / seg, L[i]), ((j + 1) * w * 6 / seg, L[i]), ((j + 1) * w * 6 / seg, L[i + 1]), (j * w * 6 / seg, L[i + 1])])
    F.append(tuple(range(seg))[::-1]); uv.append([(j * w * 6 / seg, 0) for j in range(seg)][::-1]); V = np.array(V); f = F[seg]; c = V[seg:2 * seg].mean(0)
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[f[0]] - c) < 0: F = [f[::-1] for f in F]; uv = [u[::-1] for u in uv]
    return V, F, uv

def strands(q, w, across, along, size=.0016, depth=.0006):
    c, l = across / size, along / size; n = lambda f, g, k: noise(np.stack([c * f + noise(np.stack([c * .15, l * .05, 0 * c], 1), 1, k + 9) * 1.5, l * g, 0 * c], 1), 1, k); a, b, e = n(1.6, .030, 3), n(.62, .022, 4), n(.22, .015, 5); q.h[w] += (a * .45 + b * .8 + e * .9) * depth; q.var[w] += b * .11 + a * .07 + e * .09; q.ao[w] *= .78 + .22 * smooth(-.5, .4, b + e)

def head(kind):
    male = kind == 'Head_Beard'; src = K.person('male' if male else 'female'); keep = [t in K.HEAD + (K.NECK,) for t in src.tag]; g = src.cut(keep)
    if not male: g.V = (g.V - np.array((0, -.0804, 1.4633))) * 1.02 + EYE; zz, yy = g.V[:, 2], g.V[:, 1]; dn = np.clip(1.605 - zz, 0, .085) * smooth(.06, .0, yy); g.V[:, 2] -= dn * .16; g.V[:, 0] *= 1 - .115 * smooth(1.62, 1.56, zz) * smooth(1.47, 1.50, zz) * smooth(.05, -.01, yy); g.V[:, 0] *= 1 - .05 * smooth(.02, .05, yy) * 0; low = smooth(1.56, 1.47, g.V[:, 2]); g.V[:, 0] *= 1 + .16 * low; g.V[:, 1] += .010 * low
    ex = .0406 if male else .0473 * 1.02; V = g.V; x, y, z = V.T; ax = np.abs(x)
    if male: j = smooth(1.60, 1.53, z) * smooth(.02, .08, ax); V[:, 0] *= 1 + .07 * j; b = np.exp(-(((ax - .040) / .034) ** 2 + ((z - 1.664) / .012) ** 2)) * smooth(-.06, -.10, y); V[:, 1] -= b * .0050; V[:, 2] -= b * .0035; n = np.exp(-((x / .016) ** 2 + ((z - 1.612) / .012) ** 2)) * smooth(-.11, -.14, y); V[:, 1] -= n * .0040
    else: b = np.exp(-(((ax - .040) / .034) ** 2 + ((z - 1.668) / .012) ** 2)) * smooth(-.06, -.10, y); V[:, 1] -= b * .0015; ch = np.exp(-(((ax - .066) / .020) ** 2 + ((z - 1.592) / .013) ** 2)); V[:, 1] -= ch * .0045; V[:, 0] *= 1 + ch * .02; hol = np.exp(-(((ax - .060) / .016) ** 2 + ((z - 1.556) / .016) ** 2)) * (y < -.03); V[:, 1] += hol * .0045; n = np.exp(-((x / .012) ** 2 + ((z - 1.618) / .016) ** 2)) * smooth(-.10, -.13, y); V[:, 1] -= n * .0035; chin = np.exp(-((x / .020) ** 2 + ((z - 1.492) / .014) ** 2)) * smooth(-.09, -.11, y); V[:, 1] -= chin * .0045
    c_ = np.stack([ax - ex, y - EYE[1], z - EYE[2]], 1); e_ = np.degrees(np.arctan2(c_[:, 2], -c_[:, 1])); f_ = smooth(0, 9, e_) * smooth(58, 24, e_) * smooth(.058, .046, np.linalg.norm(c_, axis=1)) * (c_[:, 1] < .004); t_ = np.radians((9.5 if male else 10.5) * f_); V[:, 1], V[:, 2] = EYE[1] + c_[:, 1] * np.cos(t_) - c_[:, 2] * np.sin(t_), EYE[2] + c_[:, 1] * np.sin(t_) + c_[:, 2] * np.cos(t_)      # lids at rest: calm, not startled
    g.V = V; N = g.N; tr = g.tree(); W = np.zeros((len(V), len(names))); hd = smooth(1.475, 1.535, z + .35 * (y + .02)); W[:, names.index('head')] = hd; W[:, names.index('neck')] = (1 - hd) * smooth(1.40, 1.45, z); W[:, names.index('chest')] = 1 - W.sum(1)
    d = np.stack([ax - ex, y - EYE[1], z - EYE[2]], 1); far = np.linalg.norm(d, axis=1); el = np.degrees(np.arctan2(d[:, 2], -d[:, 1])); lid = smooth(0, 9, el) * smooth(58, 24, el) * smooth(.058, .046, far) * (d[:, 1] < .004); W *= (1 - lid)[:, None]; W[:, names.index('lids')] = lid
    p = Part(kind, arm, names); lo = g.loops(); openings = [l for l in lo if V[l, 1].mean() < -.05 and len(l) > 12]; p.add(V, g.F, W, 'skin', C, .34, N=N); hb = bone(('head', 1.)); hl = HATLINE(y); rs = np.random.RandomState(7 if male else 9)
    surf = lambda q, up, far=.12: hit(tr, np.asarray(q, float), unit(up), far); c0 = np.array((0, -.012, 1.665))
    # hair close to the skull, thicker towards the crown and thinning out at the hairline
    a = np.arctan2(ax, -(y - .0)); line = np.interp(np.degrees(a), (0, 40, 62, 74, 86, 98, 112, 130, 180), (1.735, 1.730, 1.700, 1.640, 1.612, 1.655, 1.600, 1.545, 1.535) if male else (1.735, 1.730, 1.705, 1.672, 1.650, 1.660, 1.610, 1.560, 1.548)); ear = np.exp(-(((ax - .118) / .022) ** 2 + ((y - .002) / .026) ** 2 + ((z - 1.612) / .042) ** 2)) > .35; k = smooth(-.004, .012, z - line) * ~ear; f = [q for q in g.F if k[list(q)].min() > .02 and z[list(q)].mean() < hl[list(q)].mean() + .035 and y[list(q)].mean() > -.118]; u = np.unique(np.concatenate([np.array(q) for q in f])); re = {int(i): j for j, i in enumerate(u)}; th = (.0075 if male else .0055); p.add(V[u] + N[u] * (k[u] * th - .0012)[:, None], [[re[i] for i in q] for q in f], hb(len(u)), 'hair', A, .30)
    def tuft(path, w, t, up, tag='lock', mask=A): v, f, uv = lock(path, w, t, up); p.add(v, f, hb(len(v)), tag, np.array(mask, float) * (1 + rs.rand() * .0), .32, uv=uv)
    def on(az, zz, out_=.004): t = math.radians(az); u = np.array((math.sin(t), -math.cos(t), 0)); q, n = surf(c0 * (1, 1, 0) + np.array((0, 0, zz)) + u * .13, u, .2); return q + n * out_, n
    if male:
        for row, (z0, ln) in enumerate(((1.704, .084), (1.676, .080), (1.646, .074), (1.614, .064), (1.586, .048))):
            for az in np.arange(76 if row < 2 else 110, 181, 10.5):
                for s in ((1, -1) if az < 178 else (1,)):
                    if 84 < az < 112 and z0 < 1.66: continue
                    t = az + rs.uniform(-4, 4) + (row % 2) * 5; dz = ln * rs.uniform(.8, 1.2); tw = rs.uniform(-1, 6); q = [on(s * (t + i * tw), z0 + .010 - dz * i / 3, .0030 + .0030 * math.sin(math.pi * min(1, i / 2.6))) for i in range(4)]; tuft([a_ for a_, _ in q], .0135 * rs.uniform(.8, 1.2), .0036, q[1][1])
        for s in (1, -1):                                                          # sideburns into the beard
            for i in range(3): q = [on(s * (68 + i * 7 + j * 1.5), 1.655 - .022 * i * .3 - j * .020, .0035) for j in range(4)]; tuft([a_ for a_, _ in q], .0095, .0042, q[1][1], mask=B)
        # beard: a thick base over jaw and chin, tufts for its outline, and a moustache
        mouth = np.array((0, -.150, 1.5445)); zt = 1.553 + .075 * smooth(-.105, -.025, y); jaw = smooth(zt + .009, zt - .007, z) * smooth(-.004, -.022, y) * smooth(1.462, 1.480, z); lips = np.exp(-((x / .031) ** 4 + ((z - 1.543) / .0125) ** 4)) * (y < -.10); must = np.exp(-(((ax - .016) / .026) ** 4 + ((z - 1.5605) / .0065) ** 4)) * (y < -.11); k2 = np.maximum(jaw * (1 - smooth(.25, .6, lips)), must) * (1 - np.exp(-((x / .034) ** 4 + ((z - 1.586) / .0215) ** 4)) * (y < -.125)); inner = np.array([t in (48, 49) for t in g.tag]); f = [q for q, i in zip(g.F, inner) if not i and k2[list(q)].min() > .06]; u = np.unique(np.concatenate([np.array(q) for q in f])); re = {int(i): j for j, i in enumerate(u)}; p.add(V[u] + N[u] * (k2[u] * .0085 - .0010)[:, None] + np.array((0, -.004, -.006)) * (k2[u] * smooth(1.53, 1.49, z[u]) * smooth(.06, .02, ax[u]))[:, None], [[re[i] for i in q] for q in f], hb(len(u)), 'beard', B, .28)
        for row, (zz, n_, ln) in enumerate(((1.540, 10, .046), (1.520, 13, .054), (1.500, 13, .056))):
            for i in range(n_):
                az = (i / (n_ - 1) * 2 - 1) * (72 - row * 6) + rs.uniform(-3, 3); q, n_v = on(az, zz + .022 * (abs(az) / 72) ** 1.5, .0040); front_ = 1 - abs(az) / 80; dn = unit(np.array((-math.sin(math.radians(az)) * .25, -.10 * front_, -1))); L_ = ln * (.55 + .65 * front_) * rs.uniform(.85, 1.15); tuft([q, q + dn * L_ * .35 + n_v * .005, q + dn * L_ * .72 + n_v * .004, q + dn * L_ + n_v * -.003], .0115 * rs.uniform(.8, 1.25), .0042, n_v, mask=B)
        for s in (1, -1):
            for i in range(4): q0, n_v = surf((s * (.006 + i * .0085), -.2, 1.566 - i * .0012), (0, -1, 0)); e = unit((s * (.75 + .1 * i), .15 * i, -.42 - .10 * i)); tuft([q0 + n_v * .003, q0 + n_v * .0085 + e * .009, q0 + n_v * .0080 + e * .020, q0 + n_v * .004 + e * .031], .0062, .0045, n_v, mask=B)
    else:
        bk_ = surf((0, .2, 1.655), (0, 1, 0), .3)[0]; tail = bk_ + np.array((0, .006, 0))
        for row, zz in enumerate((1.702, 1.672, 1.640, 1.606, 1.575)):                # combed back into the band
            for az in np.arange(80 if row < 2 else 116, 172, 11.5):
                for s in (1, -1): t = az + rs.uniform(-2, 2); st = [on(s * (t + (172 - t) * i / 3), zz + (tail[2] - .006 * (row - 2) - zz) * (i / 3) ** 1.3, .0040 + .0022 * math.sin(math.pi * i / 3)) for i in range(4)]; tuft([a_ for a_, _ in st], .0120, .0042, st[1][1])
        for s in (1, -1):                                                          # loose strands beside the face
            for i, (az, ln) in enumerate(((66, .125), (72, .095), (60, .080))): q0, n_v = on(s * az, 1.700 - .003 * i, .006); tuft([q0, q0 + n_v * .010 + (0, 0, -.35 * ln), q0 + n_v * .007 + (s * .004, -.004, -.72 * ln), q0 + n_v * -.002 + (-s * .004, -.006, -ln)], .0075 - .001 * i, .0035, n_v)
        for i in range(20):                                                        # the tail itself
            a_ = 2 * math.pi * i / 20; r = .009 + .007 * (i % 3); o = np.array((math.cos(a_) * r, 0, math.sin(a_) * r)); sw = rs.uniform(-.012, .012); ln = rs.uniform(.86, 1.10); tuft([tail + o * .8, tail + o * 1.5 + (0, .030, .004), tail + o * 2.0 + (sw * .5, .052, -.050 * ln), tail + o * 1.9 + (sw, .052, -.120 * ln), tail + o * 1.3 + (sw * 1.4, .046, -.185 * ln), tail + o * .4 + (sw * 1.2, .058, -.245 * ln)], .0125, .0068, unit(o + np.array((0, .012, 0))))
        b = Build(21); b.lathe([(.0150, -.006), (.0185, -.004), (.0195, 0), (.0185, .004), (.0150, .006)], tail + (0, .010, .001), (1, 1, 1), seg=22, rot=R(-90), a=0); put(p, b, 'head', 'band', D, .2)
    # brows and lashes
    for s in (1, -1):
        zz = 1.6685 if male else 1.6705; pts = [(ex + dx, zz + dz) for dx, dz in ((-.027, -.0075 if male else -.0045), (-.012, -.0010 if male else .0004), (.004, .0036), (.018, .0034), (.031, -.0030))]; P_ = [surf((s * a_, -.2, b_), (0, -1, .1)) for a_, b_ in pts]; w_ = np.interp(np.linspace(0, 1, 13), (0, .2, .5, .8, 1), (.0050, .0070, .0060, .0040, .0012)) * (1.12 if male else .86); path = np.array(spline([q for q, _ in P_], 3)); v, f = strip(tr, path, (0, 0, 1), unit((s * .12, -1, .05)), w_[:len(path)], .0034 if male else .0022, prof=((-1, -.4), (-.7, .55), (0, 1), (.7, .55), (1, -.4)), smooth_=1); p.add(v, f, hb(len(v)), 'brow', B, .22)
        arc = []
        for t in np.linspace(-1, 1, 17): az = math.radians(t * 36 * s * s + 3); e_ = math.radians(9.0 - 10 * t * t if male else 10.5 - 11 * t * t); u = np.array((math.sin(az) * math.cos(e_) * s, -math.cos(az) * math.cos(e_), math.sin(e_))); arc.append((s * ex, EYE[1], EYE[2]) + u * (.0400))
        L_ = .0016 if male else .0052; wl = np.zeros((34, len(names))); wl[:, names.index('lids')] = 1; vv = np.array([q for a_ in arc for q in (a_, a_ + unit(a_ - np.array((s * ex, EYE[1], EYE[2] - .010))) * L_ + np.array((0, 0, L_ * .55)))]); f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(16)]; f = f if np.cross(vv[f[8][1]] - vv[f[8][0]], vv[f[8][2]] - vv[f[8][0]]) @ np.array((0, -1, .6)) > 0 else [q[::-1] for q in f]; p.add(vv, f, wl, 'lash', (.10, .10, 0), .2)
    def paint(q):
        P = q.P; w = q.of('skin'); x, y, z = P.T; ax = np.abs(x); q.skin(w, 1.5); M = q.mask; red = lambda c, r, k: k * np.exp(-(((ax - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2))
        lipsz = 1.5445 if male else 1.5345; my = -.150; bl = red((.058, -.105, 1.590), (.024, .05, .018), .30 if male else .36) + red((0, -.165, 1.590), (.017, .03, .012), .26) + red((.125, .0, 1.62), (.02, .04, .04), .28) + red((0, -.13, 1.50), (.03, .05, .012), .10); bl = np.clip(bl, 0, .45) * w; M[:] = M * (1 - bl[:, None]); q.var[w] += bl[w] * .10
        lp = np.exp(-((x / .027) ** 4 + ((z - lipsz) / (.0088 if male else .0105)) ** 4)) * (y < -.12) * w; lp = np.clip(lp * 1.5, 0, 1) * (.75 if male else .92); M[:] = M * (1 - lp[:, None]); q.gloss += lp * .16; q.h[w] -= (np.sin(x[w] * 2 * math.pi / .0024 + noise(P[w], 90, 2) * 2) * .5 + .5) * lp[w] * .00025; ln_ = np.exp(-((z - lipsz) / .0011) ** 2) * (ax < .028) * (y < -.12) * w; q.ao *= 1 - ln_ * .55
        for l in openings:                                                         # the wet rim and the shadow of the lashes
            c = V[l]; ix, d, _ = Line(c, closed=True).near(P, .009); j = ix[w[ix]]; d = d[w[ix]]; e = np.exp(-(d / .0016) ** 2); M[j] = M[j] * (1 - .55 * e)[:, None]; q.gloss[j] += e * .2; q.ao[j] *= 1 - .45 * np.exp(-(d / .0042) ** 2)
        fr = (z > 1.675) & (y < -.08) & w; q.h[fr] -= sum(np.exp(-((z[fr] - z0 - .004 * np.cos(x[fr] * 34) + noise(P[fr], 40, 6) * .0016) / .0010) ** 2) for z0 in (1.690, 1.703)) * (.0009 if male else .0003) * smooth(.062, .035, ax[fr])
        for s in (1, -1):
            e = np.array((s * ex, -.115, 1.630)); far = np.linalg.norm(P - e, axis=1); bag = np.exp(-((far - .032) / .0022) ** 2) * smooth(1.624, 1.612, z) * w; q.h -= bag * (.0010 if male else .0004); q.ao *= 1 - bag * (.16 if male else .08)
            if male:
                cr = (x * s > ex + .026) & w & (far < .060); an = np.arctan2(z[cr] - 1.628, x[cr] * s - ex); q.h[cr] -= np.exp(-((np.abs(((an / .30) % 1) - .5)) / .10) ** 2) * .0007 * smooth(.034, .040, far[cr]) * smooth(.060, .048, far[cr]) * smooth(.6, .3, np.abs(an))
                q.seam([surf((s * a_, -.2, b_), (0, -1, 0))[0] for a_, b_ in ((.020, 1.590), (.028, 1.578), (.036, 1.566), (.041, 1.555))], w, .0010, .0026)
        if male:
            st = np.clip(smooth(1.600, 1.575, z + .25 * np.clip(y + .10, -.05, .2)) * smooth(.01, -.02, y) * smooth(1.45, 1.48, z), 0, 1) * w * (1 - np.clip(lp * 2, 0, 1)); sp = smooth(.1, .7, noise(P, 1400, 4)) * .35 + .22; M[:] = M * (1 - (st * sp)[:, None]) + np.array(B, float) * (st * sp)[:, None]
            sc = [surf(a_, (.55, -1, 0))[0] for a_ in ((.068, -.13, 1.612), (.073, -.13, 1.600), (.075, -.13, 1.586), (.073, -.13, 1.574))]; q.seam(sc, w, .0008, .0013); ix, d, _ = Line(sc).near(P, .006); q.var[ix[w[ix]]] += .10 * np.exp(-(d[w[ix]] / .0016) ** 2)
        else: fk = w & (np.abs(z - 1.598) < .020) & (y < -.10) & (ax < .085); c = noise(P[fk], 330, 9); q.var[fk] -= smooth(.55, .80, c) * .08
        k = q.of('hair'); a = np.arctan2(x[k], -y[k]) * .10; (strands(q, np.nonzero(k)[0], a, z[k], .0019, .0006) if male else strands(q, np.nonzero(k)[0], z[k] + (1.655 - z[k]) * smooth(1.2, 3.0, np.abs(a / .10)) * .0, a, .0019, .0006)); k = q.of('beard'); strands(q, np.nonzero(k)[0], np.arctan2(x[k], -y[k]) * .10, z[k], .0019, .0007); k = q.of('lock'); strands(q, np.nonzero(k)[0], q.uv[k, 0], q.uv[k, 1], .0021, .0007); k = q.of('brow'); strands(q, np.nonzero(k)[0], x[k] * np.sign(x[k]) + z[k] * 1.1, z[k], .0017, .0006); k = ~w; q.var[k] += np.clip(q.wear[k], -.3, .4) * .35
    parts[kind] = p.build(1024, paint, tex, ao_reach=(.010, .040), ao_size=512); e = eyeball('Eyes_' + kind[5:], [((ex, EYE[1], EYE[2]), 1), ((-ex, EYE[1], EYE[2]), -1)], .0372, iris=(.10, .22, .26) if male else (.17, .25, .09), pupil=.20, iris_a=.46, out=.05, glint=.12); apply_weights(e, arm, names, hb(len(e.data.vertices))); parts[e.name] = e
for n in ('Head_Beard', 'Head_Ponytail'):
    if want(n): head(n)


# ================================================================ hats
def ringed(rows, n, close=True):
    """Rows of points round the head, joined into a surface that faces outwards."""
    V = np.vstack(rows); k = len(rows); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]; F += [tuple((k - 1) * n + j for j in range(n))] if close else []; f = F[n * (k // 2)]; c = V.mean(0); return V, F
def faceout(V, F, i, d): f = F[i]; return F if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ np.asarray(d, float) > 0 else [q[::-1] for q in F]
def rim_uv(V, F, n, r=.12):
    """Texture coordinates that run round and up, for knits."""
    L = np.zeros(len(V)); k = len(V) // n
    for i in range(1, k): L[i * n:(i + 1) * n] = L[(i - 1) * n] + np.linalg.norm(V[i * n:(i + 1) * n] - V[(i - 1) * n:i * n], axis=1).mean()
    o = []
    for f in F: a = [q % n for q in f]; wrap = max(a) - min(a) > n / 2; o.append([((b + (n if wrap and b < n / 2 else 0)) / n * 2 * math.pi * r, L[q]) for q, b in zip(f, a)])
    return o
def hats():
    n = 64; t = np.linspace(0, 2 * math.pi, n, endpoint=False); st, ct = np.sin(t), np.cos(t); base = np.stack([st, -ct], 1); cy = -.010; RX, RY = .1165, .1325
    def ring(k, h, dx=0., dy=0., dz=0.): x, y = base[:, 0] * (RX * k + dx), cy + base[:, 1] * (RY * k + dx) + dy; return np.stack([x, y, HATLINE(y) + h + dz], 1)
    hb = bone(('head', 1.)); front_ = np.clip(ct, 0, 1)
    if want('Hat_Ranger'):
        p = Part('Hat_Ranger', arm, names); wv = lambda s_: (.030 * np.abs(st) ** 2.2 - .013 * ct ** 2 + .004 * np.sin(3 * t + 1)) * s_ ** 1.6; br = lambda s_, h: ring(1, h, dx=.080 * s_ * (1 + .06 * np.cos(2 * t)), dz=wv(s_)); pinch = np.exp(-((np.abs(np.arctan2(st, ct)) - .62) / .30) ** 2)
        def crown(k, h, q): r = ring(k, h); r[:, :2] -= (r[:, :2] - (0, cy)) * (pinch * .17 * q)[:, None]; r[:, 2] += (-.014 * np.exp(-(np.arctan2(st, ct) / .5) ** 2) * q); return r
        def top(k, h): r = crown(k, h, 1.); r[:, 2] -= .026 * np.exp(-(r[:, 0] / .030) ** 2) * smooth(1.0, .75, k); return r
        rows = [ring(.985, .020), ring(.99, .002), br(.12, -.0015), br(.40, -.0015), br(.70, -.0015), br(.93, -.0015), br(.99, -.0008), br(1.01, .0012), br(.99, .0034), br(.93, .0040), br(.70, .0040), br(.40, .0040), br(.12, .0042), ring(1.0, .0065), crown(.995, .022, 0), crown(.975, .045, .25), crown(.95, .070, .65), crown(.925, .090, 1), crown(.90, .103, 1), crown(.85, .110, 1), top(.76, .113), top(.60, .1125), top(.42, .112), top(.22, .1115), top(.05, .1112)]; V, F = ringed(rows, n); F = faceout(V, F, n * 15, V[n * 15] - (0, cy, 1.74)); p.add(V, F, hb(len(V)), 'felt', A, .16); tr = Mesh(V, F).tree()
        P = ring(1.0, .0185); U = np.stack([st, -ct, 0 * st], 1); V, F = strip(tr, P, (0, 0, 1), U, .0115, .0032, closed=True, lift=.0004); p.add(V, F, hb(len(V)), 'leather', B, .34); bt = Mesh(V, F).tree(); u = unit((.95, -.32, 0)); o, nn = hit(bt, np.array((0, cy, HATLINE(-.05) + .0185)) + u * .16, u, .1); X = np.stack([np.cross((0, 0, 1), u), u, (0, 0, 1)], 1); b = Build(31); [b.box(o + X @ np.array(c), h, (1, 1, 1), X, bev=.0012, a=0) for c, h in (((-.013, .002, 0), (.0022, .002, .0145)), ((.013, .002, 0), (.0022, .002, .0145)), ((0, .002, .0125), (.015, .002, .0022)), ((0, .002, -.0125), (.015, .002, .0022)), ((.002, .003, 0), (.012, .0012, .0016)))]; p.add(b.V, b.F, hb(len(b.V)), 'metal', (.4, .3, .1), METAL, N=b.N)
        u = unit((-.93, -.36, 0)); o = hit(bt, np.array((0, cy, HATLINE(0) + .016)) + u * .16, u, .1)[0] + u * .002; q = np.array(spline([o + (0, 0, -.014), o + u * .006 + (0, .020, .022), o + u * .012 + (0, .052, .058), o + u * .012 + (0, .094, .082)], 5))                    # two feathers under the band
        for k, (sc, off) in enumerate(((1., 0), (.72, .012))):
            q2 = o + (q - o) * sc + u * off * .3 + np.array((0, off, -off * .3)); wd = np.interp(np.linspace(0, 1, len(q2)), (0, .22, .5, .8, 1), (.002, .010, .0135, .0105, .0012)) * (1 if k == 0 else .8); d = unit(q2[-1] - q2[0]); sd = np.cross(d, u); v, f = strip(None, q2, sd, u, wd, .0016, prof=((-1, 0), (-.5, .7), (-.06, .5), (0, 1.6), (.06, .5), (.5, .7), (1, 0), (.5, -.5), (-.5, -.5), (-1, 0)), smooth_=0); p.add(v, f, hb(len(v)), 'feather' + str(k), C if k == 0 else (.2, 0, .3), .2)
        def paint(q):
            w = q.of('felt'); P = q.P; q.leather(w, 1.6, .7); q.var[w] += fbm(P[w], 18, 4, 3) * .16; r = np.hypot((P[:, 0]) / (RX + .080), (P[:, 1] - cy) / (RY + .080)); [q.h.__setitem__(np.nonzero(w)[0], q.h[w] - np.exp(-((r[w] - k) / .006) ** 2) * .0006) for k in (.955, .925)]; a = np.arctan2(P[:, 0], P[:, 1]) * .19 / .0050 % 1
            for k in (.955, .925): e = np.exp(-((r[w] - k) / .0035) ** 2) * smooth(.1, .25, a[w]) * smooth(.9, .75, a[w]); q.h[w] += e * .0008; q.var[w] += e * .2
            w = q.of('leather'); q.leather(w, 1, 1); w = q.of('feather0', 'feather1'); y = P[w, 1] + P[w, 2]; q.h[w] += np.sin(y * 2 * math.pi / .0022 + np.abs(P[w, 1] - P[w, 2]) * 900) * .00035; q.var[w] += np.where(noise(P[w], 90, 5) > .15, -.18, .05); w = ~q.of('metal'); q.var[w] += np.clip(q.wear[w], -.3, .5) * .5
        parts['Hat_Ranger'] = p.build(1024, paint, tex, ao_reach=(.02, .08))
    if want('Hat_Beanie'):
        p = Part('Hat_Beanie', arm, names); sl = lambda r, k: r + np.array((0, .020, -.004)) * k; cu = [ring(.97, .010), ring(1.0, -.020), ring(1.045, -.0235), ring(1.075, -.019), ring(1.085, -.004), ring(1.08, .016), ring(1.06, .0245), ring(1.02, .0262), ring(.99, .022)]; V, F = ringed(cu, n, False); F = faceout(V, F, n * 4, V[n * 4] - (0, cy, 1.7)); p.add(V, F, hb(len(V)), 'cuff', B, .10, uv=rim_uv(V, F, n), dense=1.1); tr = Mesh(V, F).tree()
        rows = [ring(1.01, .012), sl(ring(1.035, .040), .1), sl(ring(1.03, .070), .35), sl(ring(.97, .098), .6), sl(ring(.85, .122), .85), sl(ring(.66, .140), 1), sl(ring(.44, .150), 1.1), sl(ring(.22, .154), 1.1), sl(ring(.05, .155), 1.1)]; rows = [r + (r - (0, cy, 1.74)) * (noise(r, 22, 6) * .035)[:, None] for r in rows]; V, F = ringed(rows, n); F = faceout(V, F, n * 2, V[n * 2] - (0, cy, 1.74)); p.add(V, F, hb(len(V)), 'dome', A, .10, uv=rim_uv(V, F, n)); o = V[-n:].mean(0) + (0, 0, .020); m2 = Build(33); v, f = rbox((.0255, .0255, .0255), .0255, 7); v = v * (1 + noise(v, 120, 4) * .10)[:, None]; p.add(o + v, f, hb(len(v)), 'bobble', C, .08)
        fw = np.array((0, -1., 0)); o = hit(tr, np.array((.052, -.3, HATLINE(-.14) - .001)), unit((.35, -1, 0)), .3)[0]; u = unit((.38, -1, 0)); V, F = patch(tr, o, np.cross((0, 0, 1), u) * -1, (0, 0, 1), u, .017, .0115, .0016, e=6, lift=.0012); p.add(V, F, hb(len(V)), 'leather', (0, 0, .30), .3)
        def paint(q):
            for g_, r in (('cuff', .0092), ('dome', .0092)): q.knit(q.of(g_), q.uv, r)
            w = q.of('bobble'); q.h[w] += fbm(q.P[w], 420, 2, 5) * .0016; q.ao[w] *= .75 + .25 * smooth(-.4, .4, fbm(q.P[w], 420, 2, 5)); w = q.of('leather'); q.leather(w, .8, 1); rimstitch(q, ('leather',), .0036, .0024)
        parts['Hat_Beanie'] = p.build(1024, paint, tex, ao_reach=(.012, .05))
    if want('Hat_Cap'):
        p = Part('Hat_Cap', arm, names); hi = lambda k: 1 + 0 * k; rows = [ring(.975, .010), ring(.99, -.010), ring(1.005, -.012), ring(1.02, -.008), ring(1.025, .012), ring(1.02, .040), ring(.985, .068), ring(.90, .092), ring(.76, .110), ring(.56, .122), ring(.34, .128), ring(.12, .130), ring(.02, .130)]; f_ = [np.clip(ct, 0, 1) ** 2 * k for k in (0, 0, 0, 0, .002, .008, .014, .014, .008, .003, 0, 0, 0)]; rows = [r + np.stack([0 * a, -a, a * .5], 1) for r, a in zip(rows, f_)]; V, F = ringed(rows, n); F = faceout(V, F, n * 5, V[n * 5] - (0, cy, 1.74)); p.add(V, F, hb(len(V)), 'cloth', A, .14); tr = Mesh(V, F).tree()
        m_ = 33; th = np.linspace(-1.10, 1.10, m_); vis = []
        for s_, h in ((0, -.0010), (.25, -.0012), (.55, -.0014), (.85, -.0014), (.97, -.0008), (1.0, .0010), (.97, .0030), (.85, .0036), (.55, .0036), (.25, .0034), (0, .0032)): e = np.clip(1 - (np.abs(th) / 1.10) ** 3.2, 0, 1); x = np.sin(th) * (RX * 1.01 + .012 * s_); y = cy - np.cos(th) * RY * 1.01 - .078 * s_ * e; vis.append(np.stack([x, y, HATLINE(cy - np.cos(th) * RY) - .004 + h - .016 * s_ * e - .020 * (x / .11) ** 2 * (.3 + .7 * s_)], 1))
        V = np.vstack(vis); k = len(vis); F = [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(k - 1) for j in range(m_ - 1)]; F = faceout(V, F, 8 * (m_ - 1) + m_ // 2, (0, 0, 1)); p.add(V, F, hb(len(V)), 'visor', B, .16); b = cap(rows[-1].mean(0) + (0, 0, .0004), (0, 0, 1), .0085); p.add(b.V, b.F, hb(len(b.V)), 'button', B, .16, N=b.N)
        fw = unit((0, -1, .22)); o = np.array((0, -.3, 1.772)); V, F = patch(tr, hit(tr, o + (0, 0, -.0), fw, .4)[0], (1, 0, 0), (0, .2, 1), fw, .030, .021, .0022, e=2.2, seg=36, lift=.0006); p.add(V, F, hb(len(V)), 'badge', C, .14)
        def paint(q):
            P = q.P; w = q.of('cloth'); a = np.arctan2(P[:, 0], -(P[:, 1] - cy)); r = np.hypot(P[:, 0], P[:, 1] - cy)
            for k in range(6): d = np.abs((a - (k * math.pi / 3) + math.pi) % (2 * math.pi) - math.pi) * r; e = np.exp(-(d[w] / .0014) ** 2); q.h[w] -= e * .0010; q.ao[w] *= 1 - e * .4; u = (P[w, 2] / .0042) % 1; s_ = np.exp(-((d[w] - .0042) / .0007) ** 2) * smooth(.1, .25, u) * smooth(.9, .75, u); q.h[w] += s_ * .0007; q.var[w] += s_ * .18
            for k in range(6): c = k * math.pi / 3 + math.pi / 6; o = hit(tr, np.array((math.sin(c) * .3, cy - math.cos(c) * .3, 1.795)), unit((math.sin(c), -math.cos(c), .6)), .5)[0]; d = np.linalg.norm(P[w] - o, axis=1); q.h[w] += np.exp(-((d - .0042) / .0012) ** 2) * .0009 - np.exp(-(d / .0026) ** 2) * .0012; q.ao[w] *= 1 - np.exp(-(d / .0028) ** 2) * .8
            q.cloth(q.of('cloth', 'visor', 'button'), q.uv, .0014, 1.1); w = q.of('visor'); e = -(P[w, 1] - cy + np.cos(np.clip(P[w, 0] / RX, -1, 1) * 1.2) * RY)
            for k in (.012, .024, .036, .048, .060): u = (P[w, 0] / .0044) % 1; s_ = np.exp(-((e - k) / .0008) ** 2) * smooth(.1, .25, u) * smooth(.9, .75, u); q.h[w] += s_ * .0007 - np.exp(-((e - k) / .0018) ** 2) * .0003; q.var[w] += s_ * .16
            w = q.of('badge'); x, z = P[w, 0], P[w, 2] - P[w, 2].min() - .021; paw = np.maximum.reduce([np.exp(-(((x - a_) / r1) ** 2 + ((z - b_) / r2) ** 2) ** 3) for a_, b_, r1, r2 in ((0, -.006, .0105, .0085), (-.0135, .003, .0042, .0055), (-.0048, .0105, .0044, .0060), (.0048, .0105, .0044, .0060), (.0135, .003, .0042, .0055))]); q.mask[w] = q.mask[w] * (1 - paw[:, None]); q.h[w] += paw * .0005; rimstitch(q, ('badge',), .0036, .0026); w = q.of('cloth', 'visor'); q.var[w] += np.clip(q.wear[w], -.3, .5) * .5
        parts['Hat_Cap'] = p.build(1024, paint, tex, ao_reach=(.02, .07))
if any(want(n) for n in ('Hat_Ranger', 'Hat_Beanie', 'Hat_Cap')): hats()


# ================================================================ gear
def gear():
    g = jacket(); tr = g.tree(); torso = g.cut([t not in (K.UPPER, K.FORE) for t in g.tag]); tt = torso.tree(); W = rig(g.V, g.F, 3); near = lambda V: near_w(g, W, tr, V); ch = bone(('chest', .85), ('spine', .15)); z = np.array((0, 0, 1.)); x = np.array((1., 0, 0)); y = np.array((0, 1., 0)); others = [(g.V, g.F)]
    def straps(q): w = q.of('leather', 'strap'); q.leather(w, 1.2, 1.1); rimstitch(q, ('leather', 'strap'), .0044); w = q.of('canvas', 'flap', 'pocket'); q.cloth(w, q.uv, .0026, 1.6, twill=False); q.var[w] += fbm(q.P[w], 14, 4, 6) * .10; f = fbm(q.P[w], 28, 3, 60); q.h[w] -= np.abs(f) ** .8 * .0032; w = q.of('roll'); q.cloth(w, q.uv, .0034, 2.0, twill=False); q.var[w] += np.where(np.abs(np.abs(q.P[w, 0]) - .125) < .010, .28, 0); w = q.of('metal'); q.var[w] += fbm(q.P[w], 120, 3, 5) * .22; w = ~q.of('metal'); q.var[w] += np.clip(q.wear[w], -.3, .5) * .5
    if want('Gear_Backpack'):
        p = Part('Gear_Backpack', arm, names); bk = hit(tt, np.array((0, .4, 1.24)), y, .5)[0][1]; o = np.array((0, bk + .066, 1.215)); v, f = rbox((.128, .070, .150), .046, 6); v = v * (1 + .05 * smooth(.05, -.15, v[:, 2]))[:, None]; v += np.stack([noise(v, 16, k) for k in (1, 2, 3)], 1) * .006; p.add(o + v, f, ch(len(v)), 'canvas', B, .12); pk = Mesh(o + v, f).tree()
        v, f = rbox((.134, .078, .030), .028, 6); v[:, 2] -= .010 * (v[:, 1] / .078) ** 2 * (v[:, 1] > 0); p.add(o + (0, .002, .148) + v, f, ch(len(v)), 'flap', B, .12); V, F = patch(pk, o + (0, .08, .080), x * -1, z, y, .118, .078, .0060, e=7, lift=.0012); p.add(V, F, ch(len(V)), 'flap', B, .12); fl = Mesh(V, F).tree()
        v, f = rbox((.078, .024, .058), .020, 5); pc = o + (0, .080, -.080); p.add(pc + v, f, ch(len(v)), 'pocket', B, .12); pt = Mesh(pc + v, f).tree(); V, F = patch(pt, pc + (0, .03, .040), x * -1, z, y, .080, .026, .0045, e=7, lift=.0016); p.add(V, F, ch(len(V)), 'flap', B, .12); c, nn = hit(Mesh(V, F).tree(), pc + (0, .05, .030), y, .1); b = cap(c, nn, .0085); p.add(b.V, b.F, ch(len(b.V)), 'metal', C, METAL, N=b.N)
        for s in (1, -1):
            v, f = rbox((.026, .042, .066), .022, 5); p.add(o + (s * .142, .004, -.050) + v, f, ch(len(v)), 'pocket', B, .12); path = [hit((pk, fl, pt), o + (s * .060, .1, zz), y, .3)[0] for zz in np.linspace(.140, -.030, 14)]; V, F = strip(None, path, x * -1, y, .0095, .0036, lift=.0052, smooth_=3); p.add(V, F, ch(len(V)), 'leather', A, .34); q = path[9] + (0, .0098, 0); b = Build(41); [b.box(q + np.array(c), h, (1, 1, 1), bev=.0014, a=0) for c, h in (((-.0125, 0, 0), (.0022, .0022, .0125)), ((.0125, 0, 0), (.0022, .0022, .0125)), ((0, 0, .0108), (.0145, .0022, .0022)), ((0, 0, -.0108), (.0145, .0022, .0022)), ((0, .001, .001), (.0016, .0016, .0115)))]; p.add(b.V, b.F, ch(len(b.V)), 'metal', C, METAL, N=b.N)
            k = [(.098, .13, 1.385), (.100, .06, 1.44), (.098, .0, 1.45), (.096, -.07, 1.41), (.104, -.13, 1.32), (.126, -.13, 1.22), (.158, -.07, 1.13), (.150, .03, 1.095), (.115, .10, 1.10)]; P, U = [], []
            for q in spline(k, 4): q = np.array(q) * (s, 1, 1); c = np.array((s * .06, -.012, min(q[2], 1.37))); u = unit(q - c); P.append(q); U.append(u)
            P = np.array([hit((tt, tr), q, u, .10)[0] for q, u in zip(P, U)]); sd = np.array([np.cross(unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]), U[i]) for i in range(len(P))]); wd = np.interp(np.linspace(0, 1, len(P)), (0, .12, .55, .66, 1), (.016, .021, .021, .0125, .0125)); P = P + U * (.0115 * smooth(1.180, 1.215, P[:, 2]) * smooth(1.345, 1.310, P[:, 2]) * (P[:, 1] < 0))[:, None]; V, F = strip(None, P, sd, U, wd, .0068, lift=.0050, smooth_=5); p.add(V, F, near(V), 'leather', A, .34)
            i = len(P) * 6 // 10; c = P[i] + U[i] * .0125; X = np.stack([unit(sd[i]), unit(U[i]), np.cross(unit(sd[i]), unit(U[i]))], 1); b = Build(42); [b.box(c + X @ np.array(a_), h, (1, 1, 1), X, bev=.0012, a=0) for a_, h in (((-.0165, 0, 0), (.0022, .002, .0115)), ((.0165, 0, 0), (.0022, .002, .0115)), ((0, 0, .0098), (.0185, .002, .0022)), ((0, 0, -.0098), (.0185, .002, .0022)))]; p.add(b.V, b.F, near(b.V), 'metal', C, METAL, N=b.N)
        ro = o + (0, .000, .218); k = 34; L_ = .182; V, F = [], []; sp = [(L_ + .002, .004), (L_ + .003, .012), (L_ - .003, .016), (L_ + .003, .022), (L_ - .003, .027), (L_ + .003, .033), (L_ - .002, .038), (L_ + .001, .044), (L_ - .006, .0490), (L_ - .03, .0505), (.105, .0505), (.094, .0455), (.083, .0505), (0, .0525)]; prof = sp + [(-a_, r) for a_, r in sp[-2::-1]]                                                                          # a rolled blanket on top
        for a_, r in prof: V += [ro + (a_, math.sin(t_) * r * (1 + .02 * math.sin(3 * t_)), math.cos(t_) * r * .94) for t_ in np.linspace(0, 2 * math.pi, k, endpoint=False)]
        V = np.array(V); F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(prof) - 1) for j in range(k)] + [tuple(range(k)), tuple((len(prof) - 1) * k + j for j in range(k))[::-1]]; F = faceout(V, F, 12 * k, V[12 * k] - ro - (V[12 * k][0], 0, 0) + (0, 0, 0)); f0 = F[-2]; F[-2] = f0 if np.cross(V[f0[1]] - V[f0[0]], V[f0[2]] - V[f0[0]])[0] > 0 else f0[::-1]; f0 = F[-1]; F[-1] = f0 if np.cross(V[f0[1]] - V[f0[0]], V[f0[2]] - V[f0[0]])[0] < 0 else f0[::-1]; p.add(V, F, ch(len(V)), 'roll', D, .08)
        for s in (1, -1): a_ = np.linspace(0, 2 * math.pi, 30, endpoint=False); P = np.array([ro + (s * .094, math.sin(t_) * .0475, math.cos(t_) * .045) for t_ in a_]); U = np.array([(0, math.sin(t_), math.cos(t_)) for t_ in a_]); V, F = strip(None, P, x, U, .0085, .0030, closed=True, smooth_=0); p.add(V, F, ch(len(V)), 'strap', A, .34)
        c = o + (-.176, .030, -.075); b = Build(43); b.lathe([(0, -.036), (.026, -.036), (.028, -.034), (.0285, .030), (.0300, .032), (.0285, .034), (.0265, .032), (.0262, -.030), (0, -.031)], c, (1, 1, 1), seg=24, a=0); b.tube(spline([c + (0, .027, .018), c + (0, .046, .012), c + (0, .046, -.012), c + (0, .027, -.018)], 4), .0032, (1, 1, 1), seg=8, a=0); p.add(b.V, b.F, ch(len(b.V)), 'metal', C, METAL, N=b.N)                                            # a tin mug
        c = o + (.176, .012, -.020); b = Build(44); rs = np.random.RandomState(3); [b.tube([c + (rs.uniform(-.006, .006) + .004 * i - .010, math.sin(t_) * (.040 + .003 * rs.rand()), math.cos(t_) * (.062 + .004 * rs.rand())) for t_ in np.linspace(0, 2 * math.pi, 26)], .0056, (1, 1, 1), seg=8, a=0, cap=False) for i in range(6)]; b.tube([c + (x_, 0 + .004 * math.sin(x_ * 200), .062 - .004) for x_ in np.linspace(-.022, .022, 6)], .010, (1, 1, 1), seg=8, a=0); p.add(b.V, b.F, ch(len(b.V)), 'rope', (0, .75, .25), .1, N=b.N)
        def paint(q): straps(q); w = q.of('rope'); q.h[w] += np.abs(np.sin(q.P[w, 1] * 500 + q.P[w, 2] * 420 + q.P[w, 0] * 500)) * .0011; w = q.of('pocket', 'flap'); rimstitch(q, ('pocket', 'flap'), .0054)
        parts['Gear_Backpack'] = p.build(1024, paint, tex, ao_reach=(.02, .08), others=others, ao_size=512)
    if want('Gear_Bandolier'):
        p = Part('Gear_Bandolier', arm, names); k = [(.112, .085, 1.425), (.108, .01, 1.455), (.090, -.06, 1.425), (.050, -.13, 1.335), (-.010, -.14, 1.245), (-.075, -.13, 1.150), (-.140, -.08, 1.075), (-.160, .0, 1.055), (-.120, .08, 1.085), (-.050, .12, 1.170), (.030, .13, 1.280), (.085, .12, 1.370)]; Q = np.array(spline(k + k[:1], 5))[:-1]; U = []
        for q in Q: c = np.array((q[0] * .45, -.012, min(q[2], 1.375))); U.append(unit(q - c))
        U = np.array(U); P = np.array([hit((tt, tr), q, u, .10)[0] for q, u in zip(Q, U)]); nn = len(P); sd = np.array([np.cross(unit(P[(i + 1) % nn] - P[i - 1]), U[i]) for i in range(nn)]); V, F = strip((tr,), P, sd, U, .0275, .0048, closed=True, lift=.0055, smooth_=6); p.add(V, F, near(V), 'leather', A, .34); st = Mesh(V, F).tree()
        for i in range(14, 38):                                                     # shells in loops, all the way down the front
            t_ = i * .92; a_ = int(t_); f_ = t_ - a_; c = P[a_] * (1 - f_) + P[a_ + 1] * f_; u = unit(U[a_] * (1 - f_) + U[a_ + 1] * f_); e = unit(sd[a_] * (1 - f_) + sd[a_ + 1] * f_); e = e if e[2] > 0 else -e; c = hit(st, c, u, .08)[0] + u * .0078; X = np.stack([np.cross(u, e), u, e], 1); X = X * (1, 1, 1) if np.linalg.det(X) > 0 else X * (-1, 1, 1); b = Build(50 + i); b.lathe([(0, -.0285), (.0098, -.0285), (.0104, -.0278), (.0104, -.0262), (.0092, -.0255), (.0092, -.0130)], c, (1, 1, 1), seg=10, rot=X, a=0); w = near(np.array([c]))[0]; p.add(b.V, b.F, np.tile(w, (len(b.V), 1)), 'metal', C, METAL, N=b.N); b = Build(90 + i); b.lathe([(.0090, -.0135), (.0090, .0275), (.0080, .0300), (0, .0302)], c, (1, 1, 1), seg=10, rot=X, a=0); p.add(b.V, b.F, np.tile(w, (len(b.V), 1)), 'hull', (.0, .0, .0), .35, N=b.N)
            V, F = strip(None, [c + X[:, 0] * math.cos(t2) * .0116 + u * math.sin(t2) * .0106 for t2 in np.linspace(-.35, math.pi + .35, 9)], e, [unit(X[:, 0] * math.cos(t2) + u * math.sin(t2)) for t2 in np.linspace(-.35, math.pi + .35, 9)], .0078, .0014, smooth_=0, ends=False); p.add(V, F, np.tile(w, (len(V), 1)), 'strap', A, .34)
        i = 40; c, u = P[i], U[i]; v, f = rbox((.046, .020, .040), .013, 5); X = np.stack([np.cross(u, z) / np.linalg.norm(np.cross(u, z)), u, z], 1); c = c + u * .030; v = c + v @ X.T; p.add(v, f, near(v), 'pocket', B, .12); V, F = patch(Mesh(v, f).tree(), c + u * .02 + z * .022, X[:, 0], z, u, .048, .020, .0040, e=7, lift=.0014); p.add(V, F, near(V), 'flap', B, .12); q, nn_ = hit(Mesh(V, F).tree(), c + u * .03 + z * .014, u, .1); b = cap(q, nn_, .0075); p.add(b.V, b.F, near(b.V), 'metal', C, METAL, N=b.N)
        def paint(q): straps(q); rimstitch(q, ('pocket', 'flap'), .0052)
        parts['Gear_Bandolier'] = p.build(1024, paint, tex, ao_reach=(.012, .05), others=others, ao_size=512)
if want('Gear_Backpack') or want('Gear_Bandolier'): gear()


# ================================================================ build
def sleeves():
    """The arms are an object of their own, so that in first person they can be drawn like the gun they hold."""
    p = parts['Body_Jacket']; o = JACKET; V, F, N, W, UV = o.got; W = W.copy(); V = V.copy()
    for s_, n in ((1, 'L'), (-1, 'R')):                                        # cuffs belong to the forearm and end above the wrist, so the glove shows
        own = [names.index(f'hand.{n}')] + [names.index(f'{f}{k + 1}.{n}') for f in H.FINGERS for k in range(3)]; W[:, names.index(f'fore.{n}')] += W[:, own].sum(1); W[:, own] = 0; t = (V - m(EL, s_)) @ np.array(m(DN, s_)); far = (V[:, 0] * s_ > .25) & (t > 0); V[far] -= np.array(m(DN, s_)) * (.036 * smooth(.08, .19, t[far]))[:, None]
    on = W[:, [names.index(f'{b}.{s}') for b in ('arm', 'fore', 'hand') for s in 'LR']].sum(1); st = np.cumsum([0] + [len(f) for f in F]); bpy.data.objects.remove(p); [bpy.data.meshes.remove(q) for q in list(bpy.data.meshes) if q.name.startswith('Body_Jacket')]
    for name, keep in (('Body_Jacket', False), ('Sleeves_Jacket', True)):
        k = [i for i, f in enumerate(F) if (on[list(f)].mean() > .5) == keep]; u = np.unique(np.concatenate([np.array(F[i]) for i in k])); re = {int(a): j for j, a in enumerate(u)}; o.got = (V[u], [tuple(re[int(q)] for q in F[i]) for i in k], N[u], W[u], np.vstack([UV[st[i]:st[i + 1]] for i in k])); parts[name] = T.placed(name, o, [(np.zeros(3), np.eye(3), lambda w: w)], arm, names)
if want('Body_Jacket'): body_jacket(); sleeves()


# ================================================================ hands, and out
def both(name, full):
    """One glove, textured once, on both arms."""
    p = Part(name, None, hand.bones()); hand.dress(p, full); o = p.build(1024, hand.paint(full), tex, ao_reach=(.006, .022)); bpy.data.objects.remove(o); [bpy.data.meshes.remove(q) for q in list(bpy.data.meshes) if q.name.startswith(name)]
    def onto(n): idx = [names.index(f'{q}.{n}') for q in hand.bones()]; return lambda W: (lambda r: (r.__setitem__((slice(None), idx), W), r)[1])(np.zeros((len(W), len(names))))
    parts[name] = T.placed(name, p, [(*HF[n], onto(n)) for n in 'LR'], arm, names)
if want('Hands_Gloves'): both('Hands_Gloves', True)
if want('Hands_Fingerless'): both('Hands_Fingerless', False)
if not only: export(out, [arm] + list(parts.values())); print('TOTAL', {n: sum(len(q.vertices) - 2 for q in o.data.polygons) for n, o in parts.items()})
if prev:
    SK1, SK2 = (.70, .36, .22), (.74, .43, .29); LEATHER, BRASS = (.075, .036, .018), (.62, .42, .16)
    PAL = dict(Sleeves_Jacket=None, Body_Jacket=[(.30, .115, .045), (.36, .055, .030), BRASS, LEATHER], Legs_Boots=[(.120, .105, .062), (.17, .085, .035), BRASS, (.085, .040, .020)], Head_Beard=[(.10, .045, .020), (.125, .055, .024), SK1, (.42, .13, .09)], Head_Ponytail=[(.30, .115, .035), (.16, .065, .025), SK2, (.52, .16, .12)],
        Hat_Ranger=[(.150, .085, .036), (.050, .024, .012), (.45, .07, .035), (.05, .03, .02)], Hat_Beanie=[(.42, .10, .030), (.24, .055, .022), (.72, .60, .42), (.05, .03, .02)], Hat_Cap=[(.060, .105, .045), (.045, .035, .022), (.62, .42, .12), (.03, .02, .015)], Gear_Backpack=[(.085, .040, .020), (.20, .150, .075), BRASS, (.16, .045, .035)], Gear_Bandolier=[(.085, .040, .020), (.20, .150, .075), BRASS, (.30, .035, .025)],
        Hands_Gloves=[(.6, .6, .6), (.20, .085, .035), SK1, (.030, .022, .018)], Hands_Fingerless=[(.62, .36, .28), (.20, .085, .035), SK2, (.030, .022, .018)])
    for n, o in parts.items(): o.data.materials.append(pal_mat('eye', None, True, .12) if n.startswith('Eyes') else T.look('Body_Jacket' if n == 'Sleeves_Jacket' else n, tex, PAL['Body_Jacket' if n == 'Sleeves_Jacket' else n]))
    for k, on in enumerate([list(parts)] if only else [('Body_Jacket', 'Sleeves_Jacket', 'Legs_Boots', 'Hands_Gloves', 'Head_Beard', 'Eyes_Beard', 'Hat_Ranger', 'Gear_Bandolier'), ('Body_Jacket', 'Sleeves_Jacket', 'Legs_Boots', 'Hands_Fingerless', 'Head_Ponytail', 'Eyes_Ponytail', 'Hat_Beanie', 'Gear_Backpack')]):
        for n, o in parts.items(): o.hide_render = n not in on
        shoot(f'{prev}_{k}', (0, 0, .94), 5.0, [(.35, -1, .12), (-.8, -.7, .15), (.5, 1, .15)], size=(760, 1000), lens=80, samples=48); shoot(f'{prev}_{k}c', (0, 0, 1.45), 2.2, [(.35, -1, .08), (-.8, -.7, .12), (.6, 1, .15)], size=(760, 760), lens=80, samples=48)
