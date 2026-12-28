"""Detailed skinned parts: collects pieces, unwraps them into one atlas and paints fine relief (seams, stitches, grain, weave) from
their real positions, so nothing has to be drawn by hand and no seam ever shows.

Two textures per part, both linear:
    <name>_M  RGB palette masks (what is left over is palette D), A = occlusion
    <name>_N  RG normal, B = gloss (above .75 it is metal), A = colour variation (.5 = none)
"""
import math, os, struct, zlib
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wg_sdf import apply_weights, set_colours


def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def png(path, img):
    """8-bit RGBA, straight alpha. img: (h, w, 4) in 0..1, first row at the bottom, like texture coordinates."""
    a = (np.clip(img[::-1], 0, 1) * 255 + .5).astype(np.uint8); h, w = a.shape[:2]; raw = np.empty((h, 1 + w * 4), np.uint8); raw[:, 0] = 1; q = a.reshape(h, w * 4); raw[:, 1:] = q; raw[:, 5:] -= q[:, :-4]
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw.tobytes(), 6)) + chunk(b'IEND', b''))


# ---------------------------------------------------------------- noise on positions
def _hash(i, j, k, s=0): h = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 974711) & 0xffffffff; h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffffff) / 16777215.
def noise(P, f, seed=0):
    q = P * f; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed) * np.abs(1 - a - t[:, 0]) * np.abs(1 - b - t[:, 1]) * np.abs(1 - c - t[:, 2])
    return o * 2 - 1
def fbm(P, f, n=3, seed=0): return sum(noise(P, f * 2 ** i, seed + i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def cells(P, f, seed=0):
    """Distance to the nearest cell wall, 0 in the creases: the look of leather."""
    q = P * f; b = np.floor(q).astype(np.int64); d1 = np.full(len(P), 9.); d2 = d1.copy()
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                c = b + (x, y, z); o = np.stack([_hash(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in (1, 2, 3)], 1); d = np.linalg.norm(c + .15 + .7 * o - q, axis=1); near = d < d1; d2 = np.where(near, d1, np.minimum(d2, d)); d1 = np.where(near, d, d1)
    return d2 - d1


class Line:
    """A path in space; gives distance from it and how far along it a point is."""
    def __init__(s, pts, step=.0012, closed=False):
        p = np.asarray(pts, float); p = np.vstack([p, p[:1]]) if closed else p; d = np.linalg.norm(np.diff(p, axis=0), axis=1); t = np.r_[0, np.cumsum(d)]; n = max(2, int(t[-1] / step)); u = np.linspace(0, t[-1], n); s.p = np.stack([np.interp(u, t, p[:, k]) for k in range(3)], 1); s.t = u; s.length = t[-1]
    def near(s, P, reach):
        """indices within reach, distance, arc length"""
        lo, hi = s.p.min(0) - reach, s.p.max(0) + reach; ix = np.nonzero(((P > lo) & (P < hi)).all(1))[0]; D = np.empty(len(ix)); T = np.empty(len(ix))
        for c in np.array_split(np.arange(len(ix)), max(1, len(ix) * len(s.p) // 6000000 + 1)):
            if len(c) == 0: continue
            q = ((P[ix[c]][:, None] - s.p[None]) ** 2).sum(2); k = q.argmin(1); D[c] = np.sqrt(q[np.arange(len(c)), k]); T[c] = s.t[k]
        m = D < reach; return ix[m], D[m], T[m]


class Paint:
    """Texels of one atlas: position, normal, which piece they belong to. Painters change height (metres), masks, gloss, variation."""
    def __init__(s, P, N, piece, tags): s.P, s.N, s.piece, s.tags = P, N, piece, tags; s.h = np.zeros(len(P)); s.mask = np.zeros((len(P), 3)); s.gloss = np.full(len(P), .1); s.var = np.full(len(P), .5); s.ao = np.ones(len(P)); s.wear = np.zeros(len(P))
    def of(s, *tags): return np.isin(s.piece, [i for i, t in enumerate(s.tags) if t in tags or any(q.endswith('*') and t.startswith(q[:-1]) for q in tags)])
    def seam(s, pts, where=None, depth=.0009, width=.0016, stitch=None, gap=.0036, closed=False, mask=None):
        """A sewn seam: a groove, and optionally a row of thread at a distance on one or both sides."""
        L = Line(pts, closed=closed); off = [abs(o) for o in (stitch or ())]; ix, d, t = L.near(s.P, max([width * 3] + [o + .003 for o in off])); ok = np.ones(len(ix), bool) if where is None else where[ix]; ix, d, t = ix[ok], d[ok], t[ok]
        s.h[ix] -= depth * np.exp(-(d / width) ** 2); s.ao[ix] *= 1 - .45 * np.exp(-(d / (width * 1.3)) ** 2)
        for o in off: a = np.exp(-((d - o) / .00055) ** 2); u = (t / gap) % 1; dash = smooth(.08, .22, u) * smooth(.92, .78, u); s.h[ix] += a * dash * .0007 - np.exp(-((d - o) / .0011) ** 2) * .00025; s.var[ix] += a * dash * .22; s.ao[ix] *= 1 - .25 * np.exp(-((d - o) / .0014) ** 2) * (1 - a * dash)
        return s
    def leather(s, w, scale=1., amount=1.):
        P = s.P[w]; c = cells(P + noise(P, 300, 5)[:, None] * .0006, 620 / scale, 3); s.h[w] += (np.clip(c, 0, .35) / .35 - 1) * .00016 * amount * scale; f = fbm(P, 38, 3, 9); s.var[w] += f * .10; s.gloss[w] += f * .05 + .03 * (np.clip(c, 0, .3) / .3 - .5); return s
    def cloth(s, w, uv, thread=.0011, amount=1., twill=True):
        """Woven threads along the cloth's own axes (uv in metres)."""
        u, v = uv[w, 0] / thread, uv[w, 1] / thread; a = np.sin(math.pi * (u + v)) if twill else np.sin(math.pi * u) * np.sin(math.pi * v); b = np.sin(2 * math.pi * u) * .3 if twill else 0; s.h[w] += (a + b) * .00010 * amount; s.var[w] += fbm(s.P[w], 22, 4, 31) * .11 + noise(s.P[w], 900, 7) * .035; return s
    def knit(s, w, uv, rib=.0060):
        u, v = uv[w, 0] / rib, uv[w, 1] / (rib * .62); a = np.abs(np.sin(math.pi * u)); z = np.abs(((v + np.abs((u % 1) - .5) * 1.1) % 1) - .5) * 2; s.h[w] += a * .0011 + (1 - z) * a * .0005; s.ao[w] *= .62 + .38 * a; s.var[w] += fbm(s.P[w], 40, 3, 17) * .10 + noise(s.P[w], 1300, 8) * .05; return s
    def skin(s, w, amount=1.): P = s.P[w]; c = cells(P, 900, 11); s.h[w] += (np.clip(c, 0, .3) / .3 - 1) * .00005 * amount; s.var[w] += fbm(P, 60, 3, 13) * .06; return s


class Part:
    def __init__(s, name, arm, names): s.name, s.arm, s.names = name, arm, names; s.V, s.F, s.N, s.W, s.M, s.G, s.T, s.tags, s.density = [], [], [], [], [], [], [], [], []; s.n = 0; s.uv = []
    def add(s, V, F, W, tag, mask=(0, 0, 0), gloss=.1, N=None, dense=1., tone=None, uv=None):
        """W: weight rows, or a bone name. uv: per-face corner coordinates in metres when the piece knows its own cloth directions."""
        V = np.asarray(V, float); F = [tuple(dict.fromkeys(int(i) for i in f)) for f in F]; keep = [len(f) > 2 for f in F]; uv = None if uv is None else [u for u, k in zip(uv, keep) if k]; F = [f for f, k in zip(F, keep) if k]
        if isinstance(W, str): w = np.zeros((len(V), len(s.names))); w[:, s.names.index(W)] = 1; W = w
        if N is None: N = normals(V, F)
        m = np.asarray(mask, float); s.V.append(V); s.F += [tuple(i + s.n for i in f) for f in F]; s.N.append(np.asarray(N, float)); s.W.append(W); s.M.append(np.tile(m, (len(V), 1)) if m.ndim == 1 else m); s.G.append(np.full(len(V), gloss) if np.isscalar(gloss) else gloss); s.T += [len(s.tags)] * len(F); s.tags.append(tag); s.density.append(dense); s.uv += [None] * len(F) if uv is None else list(uv); s.n += len(V); return s

    def rims(s, V, T):
        """The longest open edge of every piece."""
        o = {}
        for k in range(len(s.tags)):
            e = {(f[i], f[(i + 1) % len(f)]) for f, t in zip(s.F, T) if t == k for i in range(len(f))}; nxt = {a: b for a, b in e if (b, a) not in e}; best = []
            while nxt:
                i = next(iter(nxt)); l = [i]
                while nxt.get(l[-1]) not in (None, i): l.append(nxt.pop(l[-1]))
                nxt.pop(l[-1], None); best = l if len(l) > len(best) else best
            if len(best) > 7: o[k] = V[best]
        return o

    def build(s, size, paint, out, ao_reach=(.012, .06), others=(), angle=66, margin=5, ao_size=None, rays=20):
        V, N, W, M, G = np.vstack(s.V), np.vstack(s.N), np.vstack(s.W), np.vstack(s.M), np.concatenate(s.G); T = np.array(s.T)
        me = bpy.data.meshes.new(s.name); me.from_pydata([tuple(v) for v in V], [], s.F); me.update(); ob = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(ob); assert len(me.polygons) == len(s.F)
        UV = unwrap(ob, T, s.density, s.uv, angle, margin / size); me.shade_smooth(); me.normals_split_custom_set_from_vertices([tuple(q) for q in N])
        # texels
        tri = np.array([(f[0], f[i], f[i + 1]) for f in s.F for i in range(1, len(f) - 1)]); start = np.cumsum([0] + [len(f) for f in s.F]); lt = np.array([(start[k], start[k] + i, start[k] + i + 1) for k, f in enumerate(s.F) for i in range(1, len(f) - 1)]); tf = np.array([k for k, f in enumerate(s.F) for _ in range(len(f) - 2)])
        I, B = raster(UV[lt], size); on = I >= 0; ix = np.nonzero(on.ravel())[0]; t = I.ravel()[ix]; b = B.reshape(-1, 3)[ix]; look = lambda A: np.einsum('ij,ijk->ik', b, A[tri[t]]) if A.ndim == 2 else (b * A[tri[t]]).sum(1)
        P = look(V); n = look(N); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); p = Paint(P, n, T[tf[t]], s.tags); p.mask = look(M); p.gloss = look(G); p.wear = look(edges(V, N, s.F))
        # cloth directions in metres: from the piece itself, or from the atlas with its scale undone
        e = V[tri]; ar3 = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1); q = UV[lt]; ar2 = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])); scale = np.ones(len(s.tags))
        for k in range(len(s.tags)): m = T[tf] == k; scale[k] = math.sqrt(max(ar3[m].sum(), 1e-12) / max(ar2[m].sum(), 1e-12))
        yy, xx = np.divmod(ix, size); p.uv = np.stack([(xx + .5) / size, (yy + .5) / size], 1) * scale[p.piece][:, None]; own = np.array([u is not None for u in s.uv])
        if own.any():
            C = np.zeros((len(UV), 2))
            for k, u in enumerate(s.uv):
                if u is not None: C[start[k]:start[k + 1]] = np.asarray(u)[:len(s.F[k])]
            m = own[tf[t]]; p.uv[m] = np.einsum('ij,ijk->ik', b[m], C[lt[t[m]]])
        p.V, p.scale = V, scale; p.rims = s.rims(V, T); paint(p)
        # occlusion, on a coarser grid, against this part and whatever it sits next to
        # patches slide a little over the cloth, so they leave no shade under them
        bv = [(V, [f for f, t in zip(s.F, T) if s.tags[t] != 'suede']), *others]; AV, AF, k = [], [], 0
        for v, f in bv: AV.append(np.asarray(v)); AF += [tuple(i + k for i in q) for q in f]; k += len(v)
        AO = shade_ao(P, n, on, size, ao_size or size // 4, np.vstack(AV), AF, ao_reach, rays); p.ao *= AO
        # relief to normals: height differences across the texture, kept inside each island
        H = np.full(size * size, np.nan); H[ix] = p.h; H = H.reshape(size, size); isl = np.full(size * size, -1); isl[ix] = p.piece; isl = isl.reshape(size, size)
        def diff(ax):
            f = np.roll(H, -1, ax) - H; g = H - np.roll(H, 1, ax); f[np.roll(isl, -1, ax) != isl] = np.nan; g[np.roll(isl, 1, ax) != isl] = np.nan; r = np.where(np.isnan(f), g, np.where(np.isnan(g), f, (f + g) / 2)); return np.nan_to_num(r).ravel()[ix]
        per = size / scale[p.piece]; nx, ny = -diff(1) * per, -diff(0) * per; big = 1.6 / np.maximum(1.6, np.hypot(nx, ny)); nx, ny = nx * big, ny * big; l = 1 / np.sqrt(nx * nx + ny * ny + 1)
        Nm = np.zeros((size * size, 4)); Nm[:] = (.5, .5, .1, .5); Nm[ix] = np.stack([nx * l * .5 + .5, ny * l * .5 + .5, p.gloss, p.var], 1); Mm = np.zeros((size * size, 4)); Mm[:, 3] = 1; Mm[ix] = np.c_[p.mask, p.ao]
        for A, sfx in ((Mm, 'M'), (Nm, 'N')): png(os.path.join(out, f'{s.name}_{sfx}.png'), spread(A.reshape(size, size, 4), on))
        set_colours(me, np.ones((len(V), 4))); s.got = (V, s.F, N, W, UV)
        if s.arm: apply_weights(ob, s.arm, s.names, W)
        print(f'PART {s.name}: {len(tri)} triangles, {len(V)} points, atlas {size}, used {on.mean():.0%}'); return ob


def normals(V, F):
    N = np.zeros_like(V)
    for k in {len(f) for f in F}:
        f = np.array([q for q in F if len(q) == k]); q = V[f]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) if k == 3 else np.cross(q[:, 2] - q[:, 0], q[:, 3 if k == 4 else k // 2 + 1] - q[:, 1])
        for i in range(k): np.add.at(N, f[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def edges(V, N, F):
    """How much a point sticks out: 1 on worn corners, below 0 in creases."""
    s = np.zeros(len(V)); c = np.zeros(len(V)); E = np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])}))
    d = V[E[:, 1]] - V[E[:, 0]]; l = np.maximum(np.linalg.norm(d, axis=1), 1e-6); a, b = -(d * N[E[:, 0]]).sum(1) / l, (d * N[E[:, 1]]).sum(1) / l; np.add.at(s, E[:, 0], a); np.add.at(s, E[:, 1], b); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); return s / np.maximum(c, 1)


def unwrap(ob, T, density, own, angle, margin):
    me = ob.data; vl = bpy.context.view_layer; vl.update(); [o.select_set(False) for o in vl.objects if o]; vl.objects.active = ob; ob.select_set(True); lay = me.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0, area_weight=.3, correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    n = len(me.loops); lay = me.uv_layers.active; uv = np.empty(n * 2); lay.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); start = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', start); tot = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', tot)
    for k, u in enumerate(own):
        if u is not None: uv[start[k]:start[k] + tot[k]] = np.asarray(u)[:tot[k]]
    # one scale for everything, then the denser pieces get more room
    area3 = np.empty(len(me.polygons)); me.polygons.foreach_get('area', area3); lf = np.repeat(np.arange(len(tot)), tot); x, y = uv[:, 0], uv[:, 1]; nx = np.arange(n) + 1; last = start + tot - 1; nx[last] = start; a2 = np.abs(np.add.reduceat(x * y[nx] - x[nx] * y, start)) / 2
    for k in range(len(density)):
        for mine in (True, False):
            f = np.array([(t == k) and ((o is not None) == mine) for t, o in zip(T, own)])
            if f.any(): uv[f[lf]] *= math.sqrt(area3[f].sum() / max(a2[f].sum(), 1e-12)) * density[k]
    uv = pack(uv, islands(me, uv, start, tot, T), lf, margin); lay.data.foreach_set('uv', uv.ravel()); return uv


def islands(me, uv, start, tot, T):
    """Face islands: faces of one piece that meet along an edge with matching texture coordinates."""
    vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); up = list(range(len(start)))
    def root(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    seen = {}; q = np.round(uv * 1e5).astype(int)
    for f in range(len(start)):
        L = range(start[f], start[f] + tot[f])
        for k in L:
            n = start[f] + (k - start[f] + 1) % tot[f]; a, b = (vi[k], *q[k]), (vi[n], *q[n]); e = (a, b) if a < b else (b, a)
            if e in seen: up[root(f)] = root(seen[e])
            else: seen[e] = f
    return np.unique([root(f) for f in range(len(start))], return_inverse=True)[1]


def pack(uv, isl, lf, margin, g=256):
    """Fits every island into the square by its real outline, biggest first, turned to lie flat, as large as they will go."""
    L = isl[lf]; n = isl.max() + 1; shp = []; first = np.r_[True, lf[1:] != lf[:-1]]; fs = np.nonzero(first)[0]; ends = np.r_[fs[1:], len(lf)]
    for k in range(n):
        ix = np.nonzero(L == k)[0]; p = uv[ix]; best = None
        for a in np.arange(0, 90, 6): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); r = p @ np.array(((c, -s), (s, c))); w = np.ptp(r, axis=0); best = (w[0] * w[1], r) if best is None or w[0] * w[1] < best[0] - 1e-12 else best
        r = best[1]; r = r[:, ::-1] * (1, -1) if np.ptp(r[:, 0]) < np.ptp(r[:, 1]) else r; r = r - r.min(0); shp.append((ix, r, np.ptp(r[:, 0]) * np.ptp(r[:, 1])))
    shp.sort(key=lambda q: -q[2]); tri = {}
    for f0, f1 in zip(fs, ends): tri.setdefault(L[f0], []).extend([(f0, i, i + 1) for i in range(f0 + 1, f1 - 1)])
    pad = max(1, int(math.ceil(margin * g / 2 + .3)))
    def fill(r, ix, sc):
        q = r * sc * g + pad + .5; w, h = np.ceil(q.max(0)).astype(int) + pad + 1; m = np.zeros((h, w), bool); at = {int(i): k for k, i in enumerate(ix)}
        for t in tri[L[ix[0]]]:
            a, b, c = (q[at[int(i)]] for i in t); lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int); x = np.arange(lo[0], hi[0] + 1); y = np.arange(lo[1], hi[1] + 1)[:, None]; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-9: m[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] = True; continue
            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d; v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d; e = .75 / max(math.sqrt(abs(d)), .3); m[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] |= (u > -e) & (v > -e) & (1 - u - v > -e)
        o = m.copy()
        for _ in range(pad): o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; m = o.copy()
        return o
    def attempt(sc):
        occ = np.zeros((g, g)); got = []
        for ix, r, _ in shp:
            m0 = fill(r, ix, sc); ok = False; FO = np.fft.rfft2(occ, (2 * g, 2 * g))
            for turn in range(2):
                m = m0 if turn == 0 else np.rot90(m0); h, w = m.shape
                if h > g or w > g: continue
                hit = np.fft.irfft2(FO * np.conj(np.fft.rfft2(m.astype(float), (2 * g, 2 * g))), (2 * g, 2 * g))[:g - h + 1, :g - w + 1]; free = np.argwhere(hit < .5)
                if len(free): y, x = free[np.argmin(free[:, 0] * 2 + free[:, 1])]; occ[y:y + h, x:x + w] = np.maximum(occ[y:y + h, x:x + w], m); got.append((ix, r, turn, x, y, m0.shape)); ok = True; break
            if not ok: return None
        return got
    area = sum(q[2] for q in shp); hi = 1.15 / math.sqrt(area); lo = hi * .3; best = None
    for _ in range(9):
        mid = (lo + hi) / 2; r = attempt(mid)
        if r: best, lo = (r, mid), mid
        else: hi = mid
    assert best, 'islands do not fit'; out = np.empty_like(uv); got, sc = best
    for ix, r, turn, x, y, (h, w) in got: q = r * sc * g + pad + .5; q = q if turn == 0 else np.stack([q[:, 1], w - q[:, 0]], 1); out[ix] = (q + (x, y)) / g
    return out


def raster(uv, size):
    I = np.full((size, size), -1); B = np.zeros((size, size, 3)); q = uv * size - .5; lo = np.maximum(np.floor(q.min(1)).astype(int), 0); hi = np.minimum(np.ceil(q.max(1)).astype(int), size - 1)
    for t in range(len(q)):
        (ax, ay), (bx, by), (cx, cy) = q[t]; det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(det) < 1e-9: continue
        x = np.arange(lo[t, 0], hi[t, 0] + 1); y = np.arange(lo[t, 1], hi[t, 1] + 1)[:, None]; u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / det; v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / det; w = 1 - u - v; m = (u >= -.02) & (v >= -.02) & (w >= -.02)
        if m.any(): yy, xx = np.nonzero(m); Y, X = yy + lo[t, 1], xx + lo[t, 0]; I[Y, X] = t; B[Y, X, 0], B[Y, X, 1], B[Y, X, 2] = u[m], v[m], w[m]
    return I, B


def spread(A, on, steps=10):
    """Bleeds colours past the edge of every island so nothing seeps in from outside."""
    A = A.copy(); on = on.copy()
    for _ in range(steps):
        s = np.zeros_like(A); c = np.zeros(on.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): m = np.roll(on, (dy, dx), (0, 1)); s += np.roll(A, (dy, dx), (0, 1)) * m[..., None]; c += m
        new = ~on & (c > 0); A[new] = s[new] / c[new][:, None]; on |= new
    return A


def shade_ao(P, N, on, size, small, V, F, reach, rays):
    k = size // small; full = np.full(size * size, -1); full[np.nonzero(on.ravel())[0]] = np.arange(len(P)); grid = full.reshape(size, size); pick = np.full((small, small), -1)
    for dy in range(0, k, max(1, k // 2)):
        for dx in range(0, k, max(1, k // 2)): c = grid[dy::k, dx::k][:small, :small]; pick = np.where(pick < 0, c, pick)
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(map(int, f)) for f in F]); rs = np.random.RandomState(3); R = rs.randn(rays, 3); R /= np.linalg.norm(R, axis=1, keepdims=True); A = np.ones((small, small)); far = max(reach); ys, xs = np.nonzero(pick >= 0); cast = tree.ray_cast
    for y, x in zip(ys, xs):
        i = pick[y, x]; n = N[i]; o = Vector(P[i] + n * .0012); tot = hit = 0.
        for d in R:
            c = float(d @ n)
            if c < 0: d, c = d - 2 * c * n, -c
            h = cast(o, Vector(d), far); tot += c
            if h[0] is not None: hit += c * sum(max(0., 1 - h[3] / r) for r in reach) / len(reach)
        A[y, x] = 1 - .95 * hit / tot
    A = spread(A[..., None], pick >= 0, 6)[..., 0]; A = (A * 2 + np.roll(A, 1, 0) + np.roll(A, -1, 0) + np.roll(A, 1, 1) + np.roll(A, -1, 1)) / 6; ix = np.nonzero(on.ravel())[0]; yy, xx = np.divmod(ix, size); fy, fx = np.clip((yy + .5) / k - .5, 0, small - 1.001), np.clip((xx + .5) / k - .5, 0, small - 1.001); y0, x0 = fy.astype(int), fx.astype(int); ty, tx = fy - y0, fx - x0
    return A[y0, x0] * (1 - ty) * (1 - tx) + A[y0 + 1, x0] * ty * (1 - tx) + A[y0, x0 + 1] * (1 - ty) * tx + A[y0 + 1, x0 + 1] * ty * tx


def placed(name, part, copies, arm, names):
    """Copies of a finished part elsewhere on the skeleton, sharing its texture. copies: (origin, axes, function from its weights to the skeleton's)."""
    V, F, N, W, UV = part.got; vs, fs, ns, ws, us, k = [], [], [], [], [], 0; start = np.cumsum([0] + [len(f) for f in F])
    for o, X, remap in copies:
        flip = np.linalg.det(X) < 0; vs.append(o + V @ X.T); ns.append(N @ X.T); ws.append(remap(W))
        for i, f in enumerate(F): u = UV[start[i]:start[i + 1]]; fs.append(tuple(q + k for q in (f[::-1] if flip else f))); us.append(u[::-1] if flip else u)
        k += len(V)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in np.vstack(vs)], [], fs); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.vstack(us).ravel()); me.shade_smooth(); me.normals_split_custom_set_from_vertices([tuple(q) for q in np.vstack(ns)]); set_colours(me, np.ones((k, 4))); apply_weights(ob, arm, names, np.vstack(ws)); return ob


# ---------------------------------------------------------------- previews
def look(name, folder, cols, direct=None):
    """A Blender material that reads the two textures the way the game does."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; Nn, L = nt.nodes, nt.links; b = next(n for n in Nn if n.type == 'BSDF_PRINCIPLED'); im = []
    for s in 'MN': t = Nn.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(folder, f'{name}_{s}.png'), check_existing=False); t.image.colorspace_settings.name = 'Non-Color'; t.image.alpha_mode = 'CHANNEL_PACKED'; im.append(t)
    sep = Nn.new('ShaderNodeSeparateColor'); L.new(im[0].outputs[0], sep.inputs[0]); prev = Nn.new('ShaderNodeRGB'); prev.outputs[0].default_value = (*cols[3], 1); prev = prev.outputs[0]
    def mix(f, a, c, blend='MIX'):
        q = Nn.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = blend; i = [s for s in q.inputs if s.type == 'RGBA']; (L.new(f, q.inputs[0]) if not np.isscalar(f) else setattr(q.inputs[0], 'default_value', f))
        for s, v in zip(i, (a, c)): (L.new(v, s) if not isinstance(v, tuple) else setattr(s, 'default_value', (*v, 1)))
        return next(s for s in q.outputs if s.type == 'RGBA')
    def mth(op, a, c): q = Nn.new('ShaderNodeMath'); q.operation = op; [(L.new(v, s) if not np.isscalar(v) else setattr(s, 'default_value', v)) for s, v in zip(q.inputs, (a, c))]; return q.outputs[0]
    for i in range(3): prev = mix(sep.outputs[i], prev, tuple(cols[i]))
    s2 = Nn.new('ShaderNodeSeparateColor'); L.new(im[1].outputs[0], s2.inputs[0]); v = mth('MULTIPLY', im[1].outputs[1], 2.); ao = mth('MULTIPLY', im[0].outputs[1], v); cc = Nn.new('ShaderNodeCombineColor'); [L.new(ao, cc.inputs[i]) for i in range(3)]; L.new(mix(1., prev, cc.outputs[0], 'MULTIPLY'), b.inputs['Base Color'])
    L.new(mth('SUBTRACT', .92, mth('MULTIPLY', s2.outputs[2], .75)), b.inputs['Roughness']); L.new(mth('GREATER_THAN', s2.outputs[2], .75), b.inputs['Metallic'])
    x, y = mth('SUBTRACT', mth('MULTIPLY', s2.outputs[0], 2.), 1.), mth('SUBTRACT', mth('MULTIPLY', s2.outputs[1], 2.), 1.); z = mth('SQRT', mth('MAXIMUM', mth('SUBTRACT', 1., mth('ADD', mth('MULTIPLY', x, x), mth('MULTIPLY', y, y))), .01), 0); nc = Nn.new('ShaderNodeCombineColor'); L.new(s2.outputs[0], nc.inputs[0]); L.new(s2.outputs[1], nc.inputs[1]); L.new(mth('ADD', mth('MULTIPLY', z, .5), .5), nc.inputs[2]); nm = Nn.new('ShaderNodeNormalMap'); L.new(nc.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
    return m
