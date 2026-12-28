"""The person under the clothes (Blender Studio's CC0 stylised body, see third_party/README.md) and garments simulated on them."""
import math, os
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wg_tex import smooth, normals
HERE = os.path.dirname(os.path.abspath(__file__))
unit = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)
m = lambda p, s: (p[0] * s, p[1], p[2])
NECK, ARMPIT, UPPER, FORE, HIPS, THIGH, SHIN, CHEST = 6, 260, 263, 262, 258, 256, 257, 259; ANKLE, FOOT = 288, (316, 317, 318, 319, 320, 321, 322); HEAD = (27, 28, 29, 37, 44, 45, 46, 47, 48, 49)
S0, E0, W0 = np.array((.172, .022, 1.368)), np.array((.323, .037, 1.144)), np.array((.406, .004, .933)); GROW = (.022, .034)              # the arms are a touch longer than the source
UP, DN = unit(E0 - S0), unit(W0 - E0); SH = S0; EL = E0 + UP * GROW[0]; WR = EL + (W0 - E0) + DN * GROW[1]; HT = WR + unit(DN + (-.10, -.08, -.1)) * .14


class Mesh:
    def __init__(s, V, F, tag=None): s.V, s.F, s.tag = np.asarray(V, float), [tuple(int(i) for i in f if i >= 0) for f in F], tag
    @property
    def N(s): return normals(s.V, s.F)
    def near(s):
        o = [set() for _ in s.V]
        for f in s.F:
            for a, b in zip(f, f[1:] + f[:1]): o[a].add(b); o[b].add(a)
        return o
    def cut(s, keep):
        F = [f for f, k in zip(s.F, keep) if k]; used = np.unique(np.concatenate([np.array(f) for f in F])); re = {int(u): i for i, u in enumerate(used)}; q = Mesh(s.V[used], [[re[i] for i in f] for f in F], None if s.tag is None else np.asarray(s.tag)[np.asarray(keep)]); q.src = used; return q
    def loops(s):
        e = {(f[k], f[(k + 1) % len(f)]) for f in s.F for k in range(len(f))}; nxt = {a: b for a, b in e if (b, a) not in e}; out = []
        while nxt:
            i = next(iter(nxt)); l = [i]
            while nxt.get(l[-1]) not in (None, i): l.append(nxt.pop(l[-1]))
            nxt.pop(l[-1], None); out.append(l)
        return out
    def relax(s, n, lam=.5, hold=None):
        nb = s.near(); a = np.repeat(np.arange(len(nb)), [len(q) for q in nb]); b = np.array([i for q in nb for i in q]); c = np.bincount(a, minlength=len(s.V))[:, None]; k = lam if hold is None else lam * (1 - np.asarray(hold, float))[:, None]
        for i in range(n): M = np.zeros_like(s.V); np.add.at(M, a, s.V[b]); s.V = s.V + (M / np.maximum(c, 1) - s.V) * k
        return s
    def fine(s, level=1, simple=False):
        me = bpy.data.meshes.new('t'); me.from_pydata([tuple(v) for v in s.V], [], s.F); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o)
        if s.tag is not None: me.attributes.new('tag', 'INT', 'FACE').data.foreach_set('value', np.asarray(s.tag, int))
        d = o.modifiers.new('s', 'SUBSURF'); d.levels = d.render_levels = level; d.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'; r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = Mesh([v.co[:] for v in r.vertices], [p.vertices[:] for p in r.polygons], None if s.tag is None else [a.value for a in r.attributes['tag'].data]); bpy.data.objects.remove(o); return q
    def slim(s, ratio):
        """Fewer faces where the surface is flat; shading stays that of the full mesh."""
        me = bpy.data.meshes.new('t'); me.from_pydata([tuple(v) for v in s.V], [], s.F); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = Mesh([v.co[:] for v in r.vertices], [p.vertices[:] for p in r.polygons]); bpy.data.objects.remove(o); tr, N = s.tree(), s.N; q.src = np.zeros((len(q.V), 3)); near = lambda p: tr.find_nearest(Vector(p))
        for i, v in enumerate(q.V): co, _, f, _ = near(v); k = list(s.F[f]); w = 1 / (np.linalg.norm(s.V[k] - np.array(co), axis=1) + 1e-5); q.src[i] = unit((N[k] * w[:, None]).sum(0))
        if s.tag is not None: q.tag = [s.tag[near(q.V[list(f)].mean(0))[2]] for f in q.F]
        return q
    def tree(s): return BVHTree.FromPolygons([tuple(v) for v in s.V], s.F)


def person(kind='male'):
    z = np.load(os.path.join(HERE, 'third_party', 'person_stylized.npz')); b = Mesh(z[kind + '_V'], z[kind + '_F'], z[kind + '_fs']); f = b.F[0]
    if sum(np.dot(b.V[list(f)].mean(0), np.cross(b.V[f[2]] - b.V[f[0]], b.V[f[-1]] - b.V[f[1]])) for f in b.F) < 0: b.F = [f[::-1] for f in b.F]
    if kind == 'male':
        for s in (1, -1):
            f = np.array((s, 1, 1)); near = np.zeros(len(b.V), bool); near[np.unique([i for q, t in zip(b.F, b.tag) if t in (UPPER, FORE) or t == 273 or t == 359 or 272 <= t <= 286 for i in q if b.V[i, 0] * s > 0])] = True; P = b.V[near] * f; t = smooth(0, np.linalg.norm(E0 - S0), (P - S0) @ UP); u = smooth(0, np.linalg.norm(W0 - E0), (P - E0) @ DN); b.V[near] = (P + UP * GROW[0] * t[:, None] + DN * GROW[1] * u[:, None]) * f
    return b


def heat(body, arm, names):
    """Blender's own bone weights for the body; clothes take theirs from the nearest skin."""
    me = bpy.data.meshes.new('skin'); me.from_pydata([tuple(v) for v in body.V], [], body.F); o = bpy.data.objects.new('skin', me); bpy.context.scene.collection.objects.link(o); vl = bpy.context.view_layer; vl.update(); [q.select_set(False) for q in vl.objects if q]; o.select_set(True); arm.select_set(True); vl.objects.active = arm; bpy.ops.object.parent_set(type='ARMATURE_AUTO'); W = np.zeros((len(body.V), len(names))); ix = {g.index: names.index(g.name) for g in o.vertex_groups if g.name in names}
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in ix: W[v.index, ix[g.group]] = g.weight
    miss = W.sum(1) < 1e-4; print('weights missing for', miss.sum(), 'of', len(W)); bpy.data.objects.remove(o)
    if miss.any():
        good = np.nonzero(~miss)[0]
        for i in np.nonzero(miss)[0]: W[i] = W[good[((body.V[good] - body.V[i]) ** 2).sum(1).argmin()]]
    return W / W.sum(1, keepdims=True)


def take(body, W, P, soft=2, F=None, limit=4):
    """Weights for points near the body."""
    tr = body.tree(); o = np.zeros((len(P), W.shape[1]))
    for i, p in enumerate(P): co, _, f, _ = tr.find_nearest(Vector(p)); q = list(body.F[f]); w = 1 / (np.linalg.norm(body.V[q] - np.array(co), axis=1) + 1e-5); o[i] = (W[q] * w[:, None]).sum(0) / w.sum()
    if F is not None and soft:
        g = Mesh(P, F); nb = g.near(); a = np.repeat(np.arange(len(nb)), [len(q) for q in nb]); b = np.array([i for q in nb for i in q]); c = np.maximum(np.bincount(a, minlength=len(P)), 1)[:, None]
        for _ in range(soft): M = np.zeros_like(o); np.add.at(M, a, o[b]); o = .5 * o + .5 * M / c
    k = np.argsort(-o, 1)[:, limit:]; np.put_along_axis(o, k, 0, 1); return o / o.sum(1, keepdims=True)


def simulate(name, g, rest, pin, body, frames=45, bend=1.2, gap=.004, stiff=14, cache=None, gravity=.25, shrink=0., pressure=0.):
    """Drops a garment that is a little too big for its shape onto the body, so the spare cloth settles into folds."""
    if cache and os.path.exists(cache): return Mesh(np.load(cache)['V'], g.F, g.tag)
    sc = bpy.context.scene; mk = lambda n, q: (lambda me: (me.from_pydata([tuple(v) for v in q.V], [], q.F), sc.collection.objects.link(o := bpy.data.objects.new(n, me)), o)[2])(bpy.data.meshes.new(n)); o, b = mk(name, g), mk('body', body); c = b.modifiers.new('c', 'COLLISION').settings if False else b.modifiers.new('c', 'COLLISION'); b.collision.thickness_outer = gap; b.collision.cloth_friction = 12
    o.shape_key_add(name='Basis'); k = o.shape_key_add(name='rest'); k.data.foreach_set('co', np.asarray(rest).ravel()); k.value = 0; vg = o.vertex_groups.new(name='pin')
    for i in np.nonzero(pin > .001)[0]: vg.add([int(i)], float(pin[i]), 'REPLACE')
    d = o.modifiers.new('cloth', 'CLOTH'); s = d.settings; s.quality = 9; s.mass = .25; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = 6; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 8; s.shear_damping = 6; s.bending_damping = .8; s.air_damping = 2; s.vertex_group_mass = 'pin'; s.pin_stiffness = 30; s.rest_shape_key = k; s.effector_weights.gravity = gravity; s.shrink_min = shrink
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    d.collision_settings.use_collision = True; d.collision_settings.distance_min = gap; d.collision_settings.collision_quality = 3; d.point_cache.frame_start, d.point_cache.frame_end = 1, frames; sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1): sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); V = np.array([v.co[:] for v in e.data.vertices]); print('SIM', name, len(V), 'moved', np.linalg.norm(V - g.V, axis=1).max().round(3)); bpy.data.objects.remove(o); bpy.data.objects.remove(b); sc.frame_set(1)
    if cache: os.makedirs(os.path.dirname(cache), exist_ok=True); np.savez_compressed(cache, V=V)
    return Mesh(V, g.F, g.tag)


# ---------------------------------------------------------------- laying things on a surface
def hit(tree, p, up, far=.06):
    """Where a ray from outside lands: point and surface normal."""
    o, d = Vector(p + up * far * .6), Vector(-up); hs = [h for t in (tree if isinstance(tree, tuple) else (tree,)) if (h := t.ray_cast(o, d, far * 1.6))[0] is not None]          # several surfaces: the outermost
    h = max(hs, key=lambda q: np.array(q[0]) @ up) if hs else (tree[0] if isinstance(tree, tuple) else tree).find_nearest(Vector(p))
    return np.array(h[0]), np.array(h[1])

def patch(tree, o, x, y, up, w, h, rise, e=4., seg=28, prof=((.35, 1), (.70, 1), (.88, .97), (.955, .80), (1., .35), (1.01, -.6)), lift=0., bow=0., stiff=.0, taper=0.):
    """A pad with a rounded outline that follows the surface below it. stiff: 0 follows every fold, 1 stays flat."""
    o, x, up = np.asarray(o, float), unit(x), unit(up); y = unit(np.asarray(y, float) - x * (np.asarray(y, float) @ x)); c0, n0 = hit(tree, o, up); V = []; flat = lambda p: c0 + (p - o) - n0 * ((p - o) @ n0)
    def on(p): q, n = hit(tree, p, up); return (q, n) if not stiff else (q * (1 - stiff) + np.maximum((flat(p) - q) @ up, 0) * up * stiff + q * stiff, unit(n * (1 - stiff) + n0 * stiff))
    q, n = on(o); V.append(q + unit(n + up) * (rise + lift + bow))
    for r, k in prof:
        for j in range(seg):
            t = 2 * math.pi * (j + .5) / seg; c, z = math.cos(t), math.sin(t); R = r / (abs(c) ** e + abs(z) ** e) ** (1 / e); px, py = c * R * w, z * R * h; px *= 1 - taper * py / h; q, n = on(o + x * px + y * py); V.append(q + unit(n + up * .6) * (rise * k + lift + bow * max(0, 1 - r ** 3)))
    F = [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)] + [(1 + i * seg + j, 1 + (i + 1) * seg + j, 1 + (i + 1) * seg + (j + 1) % seg, 1 + i * seg + (j + 1) % seg) for i in range(len(prof) - 1) for j in range(seg)]; V = np.array(V); f = F[0]; return (V, F) if np.cross(V[f[1]] - V[0], V[f[2]] - V[0]) @ up > 0 else (V, [f[::-1] for f in F])

FLAT = ((-1, -.4), (-1, .55), (-.93, .95), (-.45, 1), (.45, 1), (.93, .95), (1, .55), (1, -.4))
def strip(tree, path, side, up, w, rise, prof=FLAT, closed=False, lift=0., ends=True, smooth_=2):
    """A band that runs along a path on a surface: straps, belts, plackets. side and up: one vector, or one per point."""
    P = np.asarray(path, float); n = len(P); S = np.broadcast_to(np.asarray(side, float), P.shape); U = np.broadcast_to(np.asarray(up, float), P.shape); w = np.broadcast_to(np.asarray(w, float), n); G = np.zeros((n, len(prof), 3)); m_ = len(prof)
    for i in range(n):
        for k, (u, _) in enumerate(prof): G[i, k] = hit(tree, P[i] + S[i] * u * w[i], U[i])[0] if tree else P[i] + S[i] * u * w[i]
    for _ in range(smooth_): q = np.concatenate([G[-1:], G, G[:1]]) if closed else np.concatenate([2 * G[:1] - G[1:2], G, 2 * G[-1:] - G[-2:-1]]); up_ = q[1:-1] * .5 + (q[:-2] + q[2:]) * .25; d = ((up_ - G) * U[:, None]).sum(2, keepdims=True); G = np.where(d > 0, up_, G * .6 + up_ * .4)
    h = np.array([q[1] for q in prof]) * rise + lift; V = G + U[:, None] * h[None, :, None]; V = V.reshape(-1, 3); F = [(i * m_ + k, i * m_ + k + 1, ((i + 1) % n) * m_ + k + 1, ((i + 1) % n) * m_ + k) for i in range(n if closed else n - 1) for k in range(m_ - 1)]
    if ends and not closed: F += [tuple(range(m_)), tuple(range((n - 1) * m_, n * m_))[::-1]]
    f = F[m_ // 2]; ok = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ U[0] > 0; return V, (F if ok else [f[::-1] for f in F])

def round_(tree, z, n=64, o=(0, -.03), tilt=0.):
    """Points round the body at a height, with their outward directions."""
    P, U = [], []
    for i in range(n): a = 2 * math.pi * i / n; d = np.array((math.sin(a), -math.cos(a), 0)); c = np.array((o[0], o[1], z - tilt * math.cos(a))); h = tree.ray_cast(Vector(c + d * .5), Vector(-d), .5); P.append(np.array(h[0]) if h[0] is not None else c + d * .15); U.append(d)
    return np.array(P), np.array(U)

def border(g, a, b):
    """The line where two tagged regions of a mesh meet, as ordered loops of points."""
    e = {}
    for f, t in zip(g.F, g.tag):
        for p, q in zip(f, f[1:] + f[:1]): e.setdefault((min(p, q), max(p, q)), []).append(t)
    nb = {}
    for (p, q), t in e.items():
        if len(t) == 2 and ((t[0] in a and t[1] in b) or (t[1] in a and t[0] in b)): nb.setdefault(p, []).append(q); nb.setdefault(q, []).append(p)
    out = []
    while nb:
        i = next((k for k, v in nb.items() if len(v) == 1), next(iter(nb))); l = [i]
        while True:
            c = nb.pop(l[-1], []); nx = [q for q in c if q in nb and q not in l]
            if not nx: break
            l.append(nx[0])
        if len(l) > 5: out.append(np.array([g.V[i] for i in l]))
    return out
