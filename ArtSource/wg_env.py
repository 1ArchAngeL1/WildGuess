"""Static mesh builder: tubes, bevelled boxes, leaf cards. Vertex colour = linear RGB, alpha = occlusion."""
import math, os, json
import bpy, numpy as np
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree
from wg_sdf import spline, export, reset, shoot

def R(x=0, y=0, z=0): return np.array(Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix())
def unit(v): v = np.array(v, float); return v / max(np.linalg.norm(v), 1e-9)
def unity(p): return [round(float(-p[0]), 4), round(float(p[2]), 4), round(float(-p[1]), 4)]

class Build:
    def __init__(s, seed=1): s.V, s.N, s.C, s.U, s.F = [], [], [], [], []; s.rs = np.random.RandomState(seed)
    def add(s, V, N, C, U, F):
        b = len(s.V); s.V += [tuple(map(float, v)) for v in V]; s.N += [tuple(map(float, n)) for n in N]; s.C += [tuple(map(float, c)) for c in C]; s.U += [tuple(map(float, u)) for u in U]
        s.F += [tuple(int(i) + b for i in f) for f in F]; return s
    def vary(s, c, a=.12): return np.clip(np.array(c, float) * (1 + (s.rs.rand() - .5) * 2 * a) * (1 + (s.rs.rand(3) - .5) * a * .5), 0, 2)

    def box(s, c, h, col, rot=None, bev=.012, a=.10):
        c, h = np.array(c, float), np.array(h, float); rot = np.eye(3) if rot is None else rot; bev = min(bev, h.min() * .7); col = s.vary(col, a)
        V, N, idx, F = [], [], {}, []
        for ax in range(3):
            for sg in (-1, 1):
                for u in (-1, 1):
                    for v in (-1, 1):
                        p = np.zeros(3); p[ax] = sg * h[ax]; o = [(ax + 1) % 3, (ax + 2) % 3]; p[o[0]] = u * (h[o[0]] - bev); p[o[1]] = v * (h[o[1]] - bev)
                        n = np.zeros(3); n[ax] = sg; k = [0, 0, 0]; k[ax] = sg; k[o[0]] = u; k[o[1]] = v; idx[(ax, *k)] = len(V); V.append(c + rot @ p); N.append(rot @ n)
        def face(ids):
            p = [V[i] for i in ids]; n = np.cross(p[1] - p[0], p[2] - p[0]); F.append(ids if n @ sum(N[i] for i in ids) > 0 else ids[::-1])
        S = (-1, 1)
        for ax in range(3):
            o = [(ax + 1) % 3, (ax + 2) % 3]
            for sg in S:
                q = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[ax] = sg; k[o[0]] = u; k[o[1]] = v; q.append(idx[(ax, *k)])
                face(q)
            for u in S:                                         # edge strips run along ax
                for v in S:
                    q = []
                    for e, f in ((-1, 0), (1, 0), (1, 1), (-1, 1)): k = [0, 0, 0]; k[ax] = e; k[o[0]] = u; k[o[1]] = v; q.append(idx[(o[f], *k)])
                    face(q)
        for a_ in S:
            for b_ in S:
                for c_ in S: face([idx[(ax, a_, b_, c_)] for ax in range(3)])
        return s.add(V, N, [col] * len(V), [(0, 0)] * len(V), F)

    def tube(s, P, r, col, seg=8, cap=True, a=.08, flute=0., tip=None, uv=1., noise=0.):
        """Tube through points P with radii r; col is one colour or one per ring."""
        P = [np.array(p, float) for p in P]; n = len(P); r = [r] * n if np.isscalar(r) else list(r); one = np.ndim(col) == 1; base = s.vary(col, a) if one else None
        V, N, C, U, F = [], [], [], [], []; ref = None; ph = s.rs.rand() * 6; L = 0
        for i in range(n):
            t = unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
            if ref is None: ref = unit(np.cross(t, (0, 0, 1) if abs(t[2]) < .9 else (1, 0, 0)))
            ref = unit(ref - t * (ref @ t)); b = np.cross(t, ref); L += np.linalg.norm(P[i] - P[i - 1]) if i else 0
            for j in range(seg + 1):
                th = 2 * math.pi * j / seg; d = ref * math.cos(th) + b * math.sin(th); f = 1 + flute * math.sin(5 * th + ph + L * .25) + noise * math.sin(7.3 * th + 3.1 * L + ph) * math.cos(2.7 * L + ph)
                V.append(P[i] + d * r[i] * f); N.append(d); C.append(base if one else col[i]); U.append((j / seg * uv, L))
        for i in range(n - 1):
            for j in range(seg): q = i * (seg + 1) + j; F.append((q, q + 1, q + seg + 2, q + seg + 1))
        if cap:
            for e, sg in ((0, -1), (n - 1, 1)):
                t = unit(P[min(e + 1, n - 1)] - P[max(e - 1, 0)]) * sg; k = len(V); cc = (tip if tip is not None else (base if one else col[e])); V.append(P[e] + t * r[e] * .08); N.append(t); C.append(cc); U.append((.5, .5))
                for j in range(seg + 1): V.append(V[e * (seg + 1) + j]); N.append(t); C.append(cc); U.append((.5, .5))
                for j in range(seg): F.append((k, k + 1 + j, k + 2 + j) if sg > 0 else (k, k + 2 + j, k + 1 + j))
        return s.add(V, N, C, U, F)

    def lathe(s, prof, c, col, seg=20, rot=None, a=.06, arc=(0, 2 * math.pi)):
        """Turned shape. List the profile from bottom to top: surfaces then face outwards, which physics needs."""
        rot = np.eye(3) if rot is None else rot; c = np.array(c, float); m = len(prof); V, N, C, U, F = [], [], [], [], []; cl = s.vary(col, a)
        for i, (r, z) in enumerate(prof):
            for k in range(2):                                  # split rings so profile edges stay crisp
                o = i + (1 if k else -1)
                if o < 0 or o >= m: o = i - (1 if k else -1)
                dr, dz = (prof[max(i, o)][0] - prof[min(i, o)][0], prof[max(i, o)][1] - prof[min(i, o)][1]); nl = math.hypot(dr, dz) or 1
                for j in range(seg + 1):
                    th = arc[0] + (arc[1] - arc[0]) * j / seg; d = np.array((math.cos(th), math.sin(th), 0)); V.append(c + rot @ (d * r + np.array((0, 0, z)))); N.append(rot @ (d * dz / nl + np.array((0, 0, -dr / nl)))); C.append(cl); U.append((j / seg, z))
        for i in range(m - 1):
            for j in range(seg): q = (i * 2 + 1) * (seg + 1) + j; p = (i * 2 + 2) * (seg + 1) + j; F.append((q, q + 1, p + 1, p))
        return s.add(V, N, C, U, F)

    def blob(s, c, r, col, sub=2, amp=.18, freq=1.6, flat=0., top=None, seed=0):
        """Rock-like blob. top = colour blended onto up-facing parts (moss)."""
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub + 1); ob = bpy.context.object; me = ob.data; V = np.array([v.co for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]; bpy.data.objects.remove(ob)
        rs = np.random.RandomState(seed); V = V / np.linalg.norm(V, axis=1, keepdims=True); d = np.ones(len(V))
        for _ in range(9): n = unit(rs.randn(3)); h = .62 + .3 * rs.rand(); pr = V @ n; d = np.where(pr * d > h, h / np.maximum(pr, 1e-6), d)      # chiselled planes
        for _ in range(5): k = rs.randn(3) * freq; d += amp * .25 * np.sin(V @ k * 2 + rs.rand() * 6)
        V = V * d[:, None] * np.array(r); V[:, 2] = np.maximum(V[:, 2], -np.array(r if np.ndim(r) else [r] * 3)[2] * (1 - flat)); Nn = np.zeros_like(V)
        for f in F: n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); Nn[list(f)] += n
        Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9); cl = s.vary(col, .1); C = np.tile(cl, (len(V), 1)) * (1 + .10 * np.sin(V @ rs.randn(3) * 5))[:, None]
        if top is not None: w = np.clip((Nn[:, 2] - .45) * 3, 0, 1)[:, None]; C = C * (1 - w) + np.array(top) * w
        return s.add(V + np.array(c), Nn, C, [(0, 0)] * len(V), F)

    def card(s, c, x, y, n, col, quad=(0, 0), col2=None, bend=0.):
        """Leaf card: centre c, half axes x / y, shading normal n, atlas quadrant."""
        c, x, y = (np.array(v, float) for v in (c, x, y)); g = unit(np.cross(x, y)) * bend; u0, v0 = quad[0] * .5, quad[1] * .5; e = .004; col2 = col if col2 is None else col2
        V = [c - x - y + g, c + x - y + g, c + x + y + g, c - x + y + g]; U = [(u0 + e, v0 + e), (u0 + .5 - e, v0 + e), (u0 + .5 - e, v0 + .5 - e), (u0 + e, v0 + .5 - e)]
        return s.add(V, [n] * 4 if np.ndim(n) == 1 else n, [col, col, col2, col2], U, [(0, 1, 2, 3)])

    def clump(s, c, r, n, size, lo, hi, centre=None, quad=(0, 0), droop=.15):
        """Fluffy leaf volume: cards on an ellipsoid shell with rounded normals."""
        c, r = np.array(c, float), np.array([r] * 3 if np.isscalar(r) else r, float); centre = c if centre is None else np.array(centre, float); lo, hi = np.array(lo), np.array(hi)
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; th = i * 2.39996 + s.rs.rand() * .5; q = math.sqrt(1 - z * z); d = np.array((q * math.cos(th), q * math.sin(th), z)); p = c + d * r * (.70 + .32 * s.rs.rand())
            nrm = unit(unit(p - c) * .75 + unit(p - centre + 1e-6) * .35 + np.array((0, 0, .25))); f = unit(d + s.rs.randn(3) * .38); x = unit(np.cross(f, (0, 0, 1)) + 1e-6); y = np.cross(f, x) ; a = s.rs.rand() * 6.28; x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
            t = np.clip((d[2] * .5 + .5) * .85 + .15 * s.rs.rand(), 0, 1); cl = (lo * (1 - t) + hi * t) * (1 + (s.rs.rand() - .5) * .18); k = size * (.75 + .5 * s.rs.rand())
            s.card(p - np.array((0, 0, droop * k * (1 - abs(d[2])))), x * k * .5, y * k * .5, nrm, cl, quad)
        return s

    def obj(s, name, ao=True, ground=True, rays=40, reach=1.6, strength=.85, occ=None):
        V, N = np.array(s.V), np.array(s.N)                            # make every face agree with its shading normals
        s.F = [f if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ N[list(f)].sum(0) >= 0 else f[::-1] for f in s.F]
        me = bpy.data.meshes.new(name); me.from_pydata(s.V, [], s.F); me.update(); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); A = np.ones(len(V))
        li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
        if ao:
            Vs, Fs = list(s.V), list(s.F)
            if occ is not None: b = len(Vs); Vs += occ.V; Fs += [tuple(i + b for i in f) for f in occ.F]
            tree = BVHTree.FromPolygons(Vs, Fs); rs = np.random.RandomState(0); D = rs.randn(rays, 3); D /= np.linalg.norm(D, axis=1, keepdims=True); cache = {}
            for i in range(len(V)):
                key = tuple(np.round(V[i], 3)) + tuple(np.round(N[i], 1))
                if key in cache: A[i] = cache[key]; continue
                o = V[i] + N[i] * .012; h = 0; w = 0
                for d in D:
                    c = d @ N[i]
                    if c <= .05: d = -d; c = -c
                    if c <= .05: continue
                    w += c; hit = tree.ray_cast(Vector(o), Vector(d), reach); dist = hit[3] if hit[0] else None
                    if ground and d[2] < -1e-3 and o[2] >= 0: g = -o[2] / d[2]; dist = g if g < reach and (dist is None or g < dist) else dist
                    if dist is not None: h += c * (1 - dist / reach) ** .7
                A[i] = cache[key] = 1 - strength * h / max(w, 1e-6)
        at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); at.data.foreach_set('color', np.c_[np.array(s.C), A][li].astype(np.float32).ravel())
        uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', np.array(s.U)[li].astype(np.float32).ravel())
        me.shade_smooth(); me.normals_split_custom_set_from_vertices([tuple(n) for n in N]); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
