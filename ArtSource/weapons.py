"""Every gun, the trackers, the flashlight and the cartridges, plus the hand pose that holds each one (weapons.json).

Parts that move are separate objects ("Metal_Cylinder", "Metal_Barrels" ...); weapons.json lists the point each one turns about.

Origin = grip, barrel towards -Y, up = +Z, the holder's right = -X.
"""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from wg_env import *
import hands as H
out = sys.argv[sys.argv.index('--') + 1]; prev = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else None
STEEL, STEEL2, SILVER = np.array((.060, .066, .082)), np.array((.105, .112, .130)), np.array((.40, .38, .34)); BRASS, DARK, RUBBER = np.array((.66, .40, .10)), np.array((.008, .008, .010)), np.array((.030, .026, .024))
WALNUT, WALNUT2 = np.array((.30, .115, .038)), np.array((.120, .042, .016)); GLOW = np.array((3.2, 2.7, 1.9))

# ---------------------------------------------------------------- modelling helpers
def fillet(pts, n=5):
    """Rounds polygon corners. pts: (y, z, radius)."""
    o = []; m = len(pts)
    for i, (y, z, r) in enumerate(pts):
        p, a, b = np.array((y, z)), np.array(pts[i - 1][:2]), np.array(pts[(i + 1) % m][:2]); u, v = a - p, b - p; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv
        if r <= 0: o.append(p); continue
        half = math.acos(np.clip(u @ v, -1, 1)) / 2; d = min(r / max(math.tan(half), 1e-3), lu * .48, lv * .48); s, e = p + u * d, p + v * d
        for k in range(n + 1): t = k / n; o.append((1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e)
    return o

def soft(V, F, angle=48):
    """Area-weighted normals, split where faces meet sharply. Returns unwelded V, N, F."""
    V = np.asarray(V, float); fn = []; at = [[] for _ in V]
    for k, f in enumerate(F):
        n = np.zeros(3)
        for i in range(1, len(f) - 1): n += np.cross(V[f[i]] - V[f[0]], V[f[i + 1]] - V[f[0]])
        fn.append(n); [at[i].append(k) for i in f]
    fn = np.array(fn); L = np.linalg.norm(fn, axis=1, keepdims=True); un = fn / np.maximum(L, 1e-14); lim = math.cos(math.radians(angle)); P, N, G, seen = [], [], [], {}
    for k, f in enumerate(F):
        g = []
        for i in f:
            q = [j for j in at[i] if un[j] @ un[k] > lim]; n = unit(fn[q].sum(0)); key = (i, *np.round(n, 2))
            if key not in seen: seen[key] = len(P); P.append(V[i]); N.append(n)
            g.append(seen[key])
        G.append(tuple(g))
    return P, N, G

def plate(b, outline, half, col, holes=(), bev=.002, res=3, x=0., warp=None, shade=None):
    """A side-view outline given thickness, with rounded edges and any holes."""
    cu = bpy.data.curves.new('p', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = max(half - bev, 1e-5); cu.bevel_depth = bev; cu.bevel_resolution = res; cu.offset = -bev
    for pts in (outline, *holes):
        P = fillet(pts); sp = cu.splines.new('POLY'); sp.points.add(len(P) - 1); sp.use_cyclic_u = True
        for q, p in zip(sp.points, P): q.co = (p[0], p[1], 0, 1)
    ob = bpy.data.objects.new('p', cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.index_update()
    V = np.array([(v.co.z, v.co.x, v.co.y) for v in bm.verts]); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); bpy.data.objects.remove(ob)
    if warp: V = np.array([warp(v) for v in V])
    P, N, G = soft(V, F); P = np.array(P); C = [col if shade is None else shade(p) for p in P]; return b.add(P + (x, 0, 0), N, C, [(0, 0)] * len(P), G)

def loft(b, secs, col, seg=28, grain=None):
    """Skin through cross-sections: (y, z, half width, half height, squareness[, tilt in degrees])."""
    m = len(secs); V, F = [], []
    for y, z, w, h, e, *t in secs:
        an = math.radians(t[0] if t else 0); up, fw = np.array((0, -math.sin(an), math.cos(an))), 0
        for j in range(seg):
            th = 2 * math.pi * j / seg; c, s = math.cos(th), math.sin(th); k = 2 / e; V.append(np.array((math.copysign(abs(c) ** k, c) * w, y, z)) + up * math.copysign(abs(s) ** k, s) * h)
    for i in range(m - 1):
        for j in range(seg): a, c = i * seg + j, i * seg + (j + 1) % seg; F.append((a, c, c + seg, a + seg))
    F += [tuple(range(seg))[::-1], tuple(range((m - 1) * seg, m * seg))]; V = np.array(V); q = sum((np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[list(f)].mean(0) - V.mean(0))) for f in F[:seg * (m - 1)])
    if q < 0: F = [f[::-1] for f in F]
    P, N, G = soft(V, F, 60); C = [col if grain is None else grain(p) for p in P]; return b.add(P, N, C, [(0, 0)] * len(P), G)

def ease(secs, k=5):
    """Smooth in-between sections."""
    S = np.array([list(s) + [0] * (6 - len(s)) for s in secs], float); return [tuple(p) for p in spline(S, k)]
def wood(p):
    """Walnut figure: long wavy streaks."""
    x, y, z = p; w = z * 130 + math.sin(y * 21) * 2.2 + math.sin(y * 7 + x * 60) * 1.6; s = .5 + .5 * math.sin(w * 1.9 + math.sin(w * .7) * 1.4); t = .5 + .5 * math.sin(y * 34 + z * 45); k = np.clip(.62 * s ** 1.6 + .30 * t, 0, 1); return WALNUT * (1 - k * .62) + WALNUT2 * k * .62
def turned(b, prof, p, col, seg=28, x=0.): b.lathe(prof, (x, 0, p), col, seg=seg, rot=R(90), a=.02)          # profile z runs towards -Y
def screw(b, x, y, z, r=.0032, col=STEEL2):
    s = np.sign(x); b.lathe([(r, 0), (r * .92, .0007), (0, .0009)] if s > 0 else [(r, 0), (r * .92, .0007), (0, .0009)], (x, y, z), col, seg=12, rot=R(0, 90 * s, 0), a=.05); b.box((x + s * .0009, y, z), (.0002, r * .8, r * .14), DARK, R(35 * s), bev=.0001)

def worn(col, by=1.7):
    """Bright edges where the finish has rubbed off: bevels face neither sideways nor straight up, down, forwards or back."""
    def f(b, n0):
        N = np.abs(np.array(b.N[n0:])); k = np.clip((.985 - N.max(1)) * 5, 0, 1) * .75
        for i, q in enumerate(k): b.C[n0 + i] = tuple(np.array(b.C[n0 + i]) * (1 - q) + np.array(col) * by * q)
    return f
def rub(b, n0, col=SILVER, by=.62): worn(np.array(col), by)(b, n0)
def onto(src, x_side, y, z):
    """Where a line from the side meets the surface of src: point and normal."""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree
    if not hasattr(src, 'tree') or src.tree[0] != len(src.F): src.tree = (len(src.F), BVHTree.FromPolygons([tuple(v) for v in src.V], [f for f in src.F]))
    h = src.tree[1].ray_cast(Vector((x_side * .2, y, z)), Vector((-x_side, 0, 0))); return (None, None) if h[0] is None else (np.array(h[0]), np.array(h[1]) * (1 if h[1][0] * x_side > 0 else -1))
def checker(b, src, side, inside, col, step=.0021, high=.0005, lean=0.):
    """Hand-cut chequering: rows of little pyramids. inside(y, z) -> bool marks the panel."""
    c, sn = math.cos(lean), math.sin(lean)
    for i in range(-40, 41):
        for j in range(-40, 41):
            u, v = (i + j) * step * .5, (i - j) * step * .82; y, z = inside.o[0] + u * c - v * sn, inside.o[1] + u * sn + v * c
            if not inside(y, z): continue
            q = [(u + step * .5, v), (u, v + step * .82), (u - step * .5, v), (u, v - step * .82)]; P = [onto(src, side, inside.o[0] + a * c - d * sn, inside.o[1] + a * sn + d * c) for a, d in q]; top, n = onto(src, side, y, z)
            if top is None or any(a is None for a, _ in P): continue
            T = top + n * high
            for k in range(4): A, B = P[k][0] - n * .0001, P[(k + 1) % 4][0] - n * .0001; m = np.cross(A - T, B - T); m = unit(m if m @ n > 0 else -m); b.add([T, A, B], [m] * 3, [np.array(col) * 1.25, np.array(col) * .55, np.array(col) * .55], [(0, 0)] * 3, [(0, 1, 2)])
class Panel:
    """An ellipse-ended strip for chequering."""
    def __init__(s, o, a, d, lean=0.): s.o, s.a, s.d, s.l = o, a, d, lean
    def __call__(s, y, z): u, v = y - s.o[0], z - s.o[1]; c, q = math.cos(s.l), math.sin(s.l); return abs((u * c + v * q) / s.a) ** 3 + abs((-u * q + v * c) / s.d) ** 3 < 1
def scroll(b, x, y, z, r, turns, start, hand, col, w=.00042, flat=0.):
    """One engraved spiral with a leaf at its heart, cut into the side at x."""
    n = int(18 * turns) + 4; P = [(x, y + math.cos(start + hand * t * turns * 2 * math.pi) * r * (1 - .80 * t), z + math.sin(start + hand * t * turns * 2 * math.pi) * r * (1 - .80 * t) * (1 - flat)) for t in np.linspace(0, 1, n)]
    b.tube(P, [w * (1.25 - .6 * i / n) for i in range(n)], col, seg=4, cap=False, a=0)
def vine(b, x, pts, r, col, w=.00042):
    """A row of scrolls along a stem, turning left and right in turn."""
    b.tube(spline([(x, y, z) for y, z in pts], 6), w * 1.1, col, seg=4, cap=False, a=0)
    for i, (y, z) in enumerate(pts): h = 1 if i % 2 else -1; scroll(b, x, y, z + h * r * .75, r, 1.6, -h * math.pi / 2, h, col, w)

# ---------------------------------------------------------------- revolver: six-shot, vented rib, full underlug
BORE, CYL = .0690, .0560
def revolver():
    m, w, cy, st, hm, tr = Build(21), Build(22), Build(61), Build(62), Build(63), Build(64)
    frame = [(.0165, .0930, .004), (-.1130, .0930, .003), (-.1130, .0300, .004), (-.0980, .0245, .006), (-.0660, .0240, .003), (-.0700, .0130, .010), (-.0690, -.0060, .013), (-.0520, -.0150, .013), (-.0240, -.0135, .012), (-.0130, .0020, .008), (-.0060, -.0100, .010), (.0120, -.0600, .006), (.0280, -.0640, .006), (.0240, -.0300, .030), (.0180, .0080, .020), (.0235, .0420, .014), (.0145, .0560, .010), (.0060, .0640, .006), (.0060, .0800, .003), (.0165, .0850, .002)]
    window, guard = [(-.1015, .0315, .003), (-.0475, .0315, .003), (-.0475, .0805, .003), (-.1015, .0805, .003)], [(-.0650, .0170, .008), (-.0640, -.0040, .010), (-.0500, -.0105, .010), (-.0270, -.0090, .010), (-.0170, .0060, .008), (-.0160, .0190, .004)]
    def slim(v): y, z = v[1], v[2]; k = 1 - .52 * float(H.smooth(.016, .004, z)) * float(H.smooth(-.012, -.026, y)); return np.array((v[0] * k, y, z))                   # the guard is thinner than the frame
    n0 = len(m.V); plate(m, frame, .0105, STEEL, holes=(window, guard), bev=.0024, warp=slim); rub(m, n0)
    turned(m, [(0, .0385), (.0205, .0385), (.0222, .0400), (.0222, .0462), (.0212, .0475), (0, .0475)], CYL, STEEL, 32)                                             # recoil shield
    # fluted cylinder
    seg, ys, V, F = 96, [(-.0485, .0208), (-.0495, .0218), (-.0560, .0220), (-.0620, .0220), (-.0660, .0220), (-.0720, .0220), (-.0800, .0220), (-.0900, .0220), (-.0980, .0219), (-.0992, .0214), (-.1000, .0202)], [], []
    for y, r in ys:
        for j in range(seg):
            th = 2 * math.pi * j / seg; f = (th - math.pi / 6) % (math.pi / 3) - math.pi / 6; k = math.exp(-(f / .19) ** 4) * float(H.smooth(-.0600, -.0740, y)); q = r * (1 - .165 * k); V.append((math.cos(th + math.pi / 2) * q, y, CYL + math.sin(th + math.pi / 2) * q))
    for i in range(len(ys) - 1):
        for j in range(seg): a, c = i * seg + j, i * seg + (j + 1) % seg; F.append((a, a + seg, c + seg, c))
    n = len(V); V += [(0, -.1002, CYL), (0, -.0485, CYL)]; F += [((len(ys) - 1) * seg + j, n, (len(ys) - 1) * seg + (j + 1) % seg) for j in range(seg)] + [(j, (j + 1) % seg, n + 1) for j in range(seg)]; V = np.array(V); F = [f if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[list(f)].mean(0) - (0, -.074, CYL)) > 0 else f[::-1] for f in F]; P, N, G = soft(V, F, 40); cy.add(P, N, [STEEL2] * len(P), [(0, 0)] * len(P), G); rub(cy, 0, SILVER, .5)
    for i in range(6): a = i * math.pi / 3 + math.pi / 2; c = (math.cos(a) * .0132, CYL + math.sin(a) * .0132); cy.lathe([(0, .1001), (.0050, .1001), (.0050, .1005), (.0058, .1005)][::-1], (c[0], 0, c[1]), DARK, seg=12, rot=R(90), a=0); cy.lathe([(0, .0483), (.0051, .0483)], (c[0], 0, c[1]), DARK, seg=14, rot=R(90), a=0); cy.lathe([(.0051, .0482), (.0062, .0482)], (c[0], 0, c[1]), STEEL2 * .6, seg=14, rot=R(90), a=0)
    [cy.box((math.cos(i * math.pi / 3) * .0217, -.0540, CYL + math.sin(i * math.pi / 3) * .0217), (.0016, .0030, .0010), DARK, R(0, -math.degrees(i * math.pi / 3), 0), bev=.0003) for i in range(6)]
    # ejector star and rod, which slide out of the back of the cylinder; the crane that carries it
    turned(st, [(0, .0474), (.0078, .0474), (.0082, .0480), (.0082, .0486)], CYL, SILVER * .8, 24); [st.box((math.cos(a) * .0088, -.0480, CYL + math.sin(a) * .0088), (.0030, .0006, .0016), SILVER * .8, R(0, -math.degrees(a), 0), bev=.0003) for a in np.arange(6) * math.pi / 3]; turned(st, [(.0022, .0480), (.0022, .1560), (.0031, .1570), (.0031, .1640), (.0022, .1652), (0, .1652)], CYL, SILVER * .7, 14)
    cr = Build(65); plate(cr, [(-.1005, .0640, .003), (-.1085, .0640, .003), (-.1085, .0270, .004), (-.1005, .0270, .004)], .0072, STEEL, bev=.0018); turned(cr, [(0, .0990), (.0062, .0990), (.0062, .1010)], CYL, STEEL2, 18)
    # barrel, rib with vents, underlug, ejector rod
    turned(m, [(.0118, .110), (.0118, .2520), (.0112, .2660), (.0098, .2690), (.0070, .2696), (.0058, .2680), (.0056, .2400), (0, .2400)], BORE, STEEL, 32); m.lathe([(0, .2430), (.0060, .2430)], (0, 0, BORE), DARK, seg=20, rot=R(90), a=0)
    plate(m, [(-.1120, .0640, .001), (-.1120, .0410, .003), (-.2480, .0410, .010), (-.2640, .0520, .010), (-.2650, .0640, .002)], .0088, STEEL, bev=.0040); turned(m, [(.0030, .112), (.0030, .1700), (.0044, .1710), (.0044, .1800), (.0030, .1815), (0, .1815)], .0452, STEEL2, 14)
    plate(m, [(-.1115, .0770, 0), (-.2600, .0770, .001), (-.2600, .0900, .003), (-.1115, .0925, 0)], .0046, STEEL, holes=[[(y, .0822, .0016), (y - .0290, .0822, .0016), (y - .0290, .0868, .0016), (y, .0868, .0016)] for y in (-.1240, -.1660, -.2080)], bev=.0010)
    plate(m, [(-.2300, .0895, 0), (-.2590, .0885, .001), (-.2570, .1010, .002), (-.2500, .1012, .002)], .0018, STEEL, bev=.0006); m.box((0, -.2535, .0972), (.0020, .0042, .0032), (1.0, .20, .03), R(14), bev=.0006, a=0)                               # orange insert
    [m.box((s * .0052, .0040, .0962), (.0030, .0058, .0040), STEEL, bev=.0008) for s in (-1, 1)]; m.box((0, .0040, .0935), (.0082, .0060, .0016), STEEL, bev=.0008)
    # hammer, trigger, latch, screws
    plate(hm, [(.0040, .0560, .003), (.0010, .0720, .003), (.0030, .0850, .003), (.0120, .0905, .003), (.0290, .0970, .003), (.0300, .0925, .002), (.0200, .0830, .006), (.0165, .0700, .008), (.0165, .0560, .003)], .0042, STEEL2, bev=.0012); hm.box((0, .0255, .0950), (.0062, .0060, .0014), STEEL2, R(22), bev=.0009); [hm.box((0, .0215 + i * .0022, .0951 + i * .0009), (.0060, .0004, .0006), DARK, R(22), bev=.0002) for i in range(4)]
    plate(tr, [(-.0300, .0240, .002), (-.0370, .0180, .006), (-.0410, .0060, .010), (-.0450, -.0030, .002), (-.0410, -.0040, .002), (-.0350, .0040, .010), (-.0300, .0130, .006), (-.0230, .0200, .003)], .0040, STEEL2, bev=.0016)
    plate(m, [(-.0260, .0560, .003), (-.0400, .0580, .003), (-.0400, .0480, .003), (-.0250, .0470, .003)], .0022, STEEL2, x=.0120, bev=.0009); [screw(m, -.0106, y, z) for y, z in ((-.0880, .0268), (-.0180, .0330), (-.0300, .0850))]; screw(m, .0106, -.0180, .0300)
    # side plate seam, scroll engraving, maker's line on the barrel, a ring at the butt
    for s in (-1, 1):
        vine(m, s * .01052, [(-.0790, .0268), (-.0660, .0262), (-.0530, .0262), (-.0400, .0280)], .0030, DARK * 1.6); scroll(m, s * .01052, -.0150, .0420, .0062, 1.9, .4, s, DARK * 1.6); scroll(m, s * .01052, .0035, .0330, .0050, 1.7, 2.2, -s, DARK * 1.6); scroll(m, s * .01052, -.0040, .0145, .0042, 1.6, 4.0, s, DARK * 1.6); scroll(m, s * .01052, -.0310, .0868, .0034, 1.5, 1.0, -s, DARK * 1.6); scroll(m, s * .00883, -.1300, .0530, .0060, 1.9, 3.1, -s, DARK * 1.6); scroll(m, s * .00883, -.1440, .0530, .0046, 1.7, 0., s, DARK * 1.6)
        [m.box((s * .01175, -.1700 - k * .0042, .0690), (.0002, .0013 if k % 3 else .0004, .0016), DARK, bev=.00005, a=0) for k in range(14)]
    m.tube([(math.cos(a) * .0052, .0180, -.0905 + math.sin(a) * .0062) for a in np.linspace(0, 2 * math.pi, 17)], .0011, SILVER, seg=6, cap=False, a=0); m.lathe([(0, -.0862), (.0030, -.0860), (.0034, -.0790)], (0, .0180, 0), STEEL, seg=12, a=0)
    # walnut grips with a steel butt, palm swell and finger grooves
    secs = [(-.0020, .0330, .0100, .0100, 2.6, 0), (.0035, .0230, .0138, .0190, 2.5, 78), (.0075, .0080, .0156, .0195, 2.4, 78), (.0115, -.0100, .0168, .0192, 2.4, 80), (.0155, -.0280, .0172, .0202, 2.4, 80), (.0200, -.0460, .0170, .0212, 2.4, 80), (.0245, -.0640, .0172, .0232, 2.5, 80), (.0270, -.0760, .0168, .0240, 2.6, 80), (.0278, -.0800, .0140, .0210, 2.6, 80)]
    S = ease(secs, 5); g = [.0016 * (1 + math.sin(z * 250 + 1.1)) * float(H.smooth(.008, -.004, z) * H.smooth(-.070, -.058, z)) for _, z, *_ in S]; S = [(y + q * .5, z, a, h - q * .5, e, t) for q, (y, z, a, h, e, t) in zip(g, S)]; loft(w, S[3:], WALNUT, 32, wood); chk = Build(66); [checker(chk, w, s, Panel((.0215, -.0520), .0135, .0190, math.radians(-14)), WALNUT * .62) for s in (-1, 1)]
    for s in (-1, 1): m.lathe([(.0052, 0), (.0050, .0010), (0, .0016)], (s * .0148, .0090, .0070), BRASS, seg=18, rot=R(0, 90 * s, 0), a=0); screw(m, s * .0171, .0170, -.0300, .0028, BRASS)
    rub(hm, 0, SILVER, .5); w.add(chk.V, chk.N, chk.C, chk.U, chk.F)
    return [('Metal', m), ('Wood', w), ('Metal_Cylinder', cy), ('Metal_Star', st), ('Metal_Crane', cr), ('Metal_Hammer', hm), ('Metal_Trigger', tr)], (0, -.270, BORE), dict(Crane=(.0045, -.1040, .0300), Cylinder=(0, -.0740, CYL), Star=(0, -.0480, CYL), Hammer=(0, .0100, .0600), Trigger=(0, -.0300, .0210))

# ---------------------------------------------------------------- shotgun: side-by-side with outside hammers
def shotgun():
    m, w, br, fo, hl, hr, lv = Build(23), Build(24), Build(71), Build(72), Build(73), Build(74), Build(75); Z = .0640; X = .0142
    for s in (-1, 1):
        c = s * X; rr = lambda y: .0142 - .0026 * float(H.smooth(.17, .60, y)); prof = [(rr(y), y) for y in np.linspace(.128, .725, 14)] + [(.0118, .7285), (.0108, .7300), (.0094, .7295), (.0092, .6900), (0, .6900)]; turned(br, prof, Z, STEEL, 28, c); br.lathe([(0, .6950), (.0094, .6950)], (c, 0, Z), DARK, seg=18, rot=R(90), a=0)
        br.lathe([(0, .1190), (.0158, .1190), (.0166, .1290), (.0150, .1420)], (c, 0, Z), STEEL2, seg=28, rot=R(90), a=.02); br.lathe([(0, .1187), (.0092, .1187)], (c, 0, Z), DARK, seg=20, rot=R(90), a=0); br.lathe([(.0092, .1186), (.0108, .1186)], (c, 0, Z), SILVER, seg=20, rot=R(90), a=0); m.lathe([(0, .1080), (.0100, .1085), (.0150, .1130), (.0156, .1184), (0, .1184)], (c, 0, Z), SILVER, seg=28, rot=R(90), a=.02); m.lathe([(0, .1188), (.0014, .1188)], (c, 0, Z), DARK, seg=8, rot=R(90), a=0)                                                  # rounded breech balls
        plate(hl if s > 0 else hr, [(-.0500, .0560, .004), (-.0560, .0700, .008), (-.0660, .0850, .006), (-.0790, .0930, .004), (-.0740, .0980, .002), (-.0560, .0930, .010), (-.0420, .0760, .012), (-.0360, .0580, .006)], .0044, STEEL2, x=s * .0215, bev=.0016)   # hammers
        (hl if s > 0 else hr).lathe([(.0058, 0), (.0054, .0018), (.0030, .0030), (0, .0032)], (s * .0262, -.0440, .0590), SILVER, seg=16, rot=R(0, 90 * s, 0)); m.lathe([(.0036, .0880), (.0036, .1130), (.0030, .1140)][::-1], (s * .0170, 0, .0800), STEEL2, seg=12, rot=R(90))
        plate(m, [(-.0360, .0540, .010), (-.1220, .0560, .006), (-.1240, .0340, .006), (-.0900, .0270, .012), (-.0420, .0300, .012)], .0020, SILVER, x=s * .0232, bev=.0010); [screw(m, s * .0252, y, z, .0030) for y, z in ((-.0660, .0420), (-.1080, .0440))]                       # side plates
    br.tube([(0, -.128, Z + .0098), (0, -.726, Z + .0080)], [.0050, .0036], STEEL, seg=10, a=0); br.box((0, -.300, Z + .0140), (.0044, .172, .0016), STEEL, bev=.0006, a=0); br.box((0, -.600, Z + .0118), (.0038, .126, .0016), STEEL, R(-.1), bev=.0006, a=0); br.tube([(0, -.130, Z - .0098), (0, -.724, Z - .0080)], [.0050, .0036], STEEL, seg=8, a=0); br.lathe([(0, -.0026), (.0024, 0), (0, .0026)], (0, -.719, Z + .0138), BRASS, seg=10, a=0)
    act = [(-.1500, .0540, .003), (-.1460, .0290, .008), (-.1120, .0220, .012), (-.0400, .0200, .012), (-.0060, .0100, .014), (.0120, .0180, .006), (.0060, .0420, .012), (-.0200, .0640, .014), (-.0600, .0740, .012), (-.1160, .0720, .003), (-.1180, .0540, .003)]
    plate(m, act, .0226, SILVER, bev=.0062, res=4, warp=lambda v: np.array((v[0] * (1 - .34 * float(H.smooth(-.060, .012, v[1]))), v[1], v[2]))); lv.tube(spline([(0, -.078, .0755), (0, -.050, .0745), (.004, -.022, .0680), (.007, -.006, .0600)], 4), list(np.interp(np.linspace(0, 1, 13), (0, .3, .8, 1), (.0052, .0040, .0050, .0056))), STEEL2, seg=12, a=0)
    # guard and two triggers
    G = spline([(0, -.0900, .0225), (0, -.0915, .0060), (0, -.0800, -.0120), (0, -.0540, -.0170), (0, -.0260, -.0120), (0, -.0060, .0030), (0, .0240, .0010), (0, .0560, -.0060)], 6); n0 = len(m.V); m.tube(G, .0040, STEEL, seg=12, a=0); m.V[n0:] = [(x * 1.45, y, z) for x, y, z in m.V[n0:]]
    for y in (-.0420, -.0640): plate(m, [(y, .0240, .002), (y - .0050, .0100, .008), (y - .0100, -.0030, .002), (y - .0066, -.0050, .002), (y - .0010, .0050, .008), (y + .0060, .0220, .002)], .0032, STEEL2, bev=.0013)
    # walnut: straight-wristed stock and a slim fore-end
    stock = ease([(-.0100, .0420, .0165, .0195, 2.5, -10), (.0150, .0290, .0172, .0205, 2.3, -14), (.0500, .0140, .0174, .0210, 2.2, -16), (.0850, .0020, .0182, .0240, 2.2, -13), (.1250, -.0110, .0202, .0340, 2.3, -7), (.1800, -.0260, .0218, .0470, 2.4, -4), (.2500, -.0390, .0222, .0575, 2.5, -2), (.3120, -.0480, .0218, .0640, 2.6, 0), (.3240, -.0492, .0216, .0650, 2.6, 0)], 5); loft(w, stock, WALNUT, 36, wood)
    loft(m, [(.3235, -.0492, .0210, .0644, 2.6), (.3260, -.0494, .0219, .0654, 2.6), (.3370, -.0502, .0219, .0654, 2.6), (.3410, -.0505, .0200, .0630, 2.6), (.3420, -.0505, .0160, .0580, 2.6)], RUBBER, 36)
    fore = ease([(-.1480, .0400, .0220, .0140, 2.6), (-.1800, .0370, .0240, .0170, 2.4), (-.2400, .0360, .0246, .0182, 2.3), (-.3100, .0390, .0230, .0166, 2.3), (-.3700, .0440, .0196, .0130, 2.2), (-.4050, .0500, .0140, .0090, 2.1)], 5); loft(fo, fore, WALNUT, 32, wood); loft(br, [(-.4000, .0490, .0150, .0098, 2.1), (-.4120, .0510, .0128, .0084, 2.1), (-.4220, .0540, .0080, .0052, 2.0), (-.4250, .0555, .0030, .0020, 2.0)], SILVER, 24)
    br.lathe([(.0052, 0), (.0048, .0012), (0, .0016)], (0, -.2600, .0174), SILVER, seg=16, rot=R(180)); plate(br, [(-.1190, .0560, .001), (-.1190, .0330, .004), (-.1700, .0300, .010), (-.1900, .0440, .010), (-.1900, .0560, .002)], .0070, STEEL2, bev=.0016)      # the lump under the barrels
    chk = Build(76)
    for s in (-1, 1):
        checker(chk, w, s, Panel((.0600, .0110), .0330, .0105, math.radians(16)), WALNUT * .62, .0026, .0006, -.26); checker(chk, fo, s, Panel((-.2700, .0400), .0620, .0095), WALNUT * .62, .0028, .0006)
        X2 = s * .02525; vine(m, X2, [(-.1130, .0420), (-.0990, .0400), (-.0850, .0390), (-.0710, .0395), (-.0560, .0410)], .0042, DARK * 1.8, .0005); scroll(m, X2, -.0480, .0470, .0044, 1.6, 1.2, s, DARK * 1.8, .0005); scroll(m, X2, -.1140, .0500, .0036, 1.5, 0, -s, DARK * 1.8, .0005)
        [br.box((s * (X + .0137), -.1700 - k * .0048, Z + .003), (.0002, .0015 if k % 4 else .0005, .0018), DARK, bev=.00005, a=0) for k in range(16)]
        br.lathe([(.0149, .1500), (.0152, .1515), (.0149, .1530)], (s * X, 0, Z), BRASS, seg=28, rot=R(90), a=0); br.lathe([(.0145, .1560), (.0148, .1570), (.0145, .1580)], (s * X, 0, Z), BRASS, seg=28, rot=R(90), a=0)
    n1 = len(w.V); w.add(chk.V[:], chk.N[:], chk.C[:], chk.U[:], chk.F[:]); keep = [i for i, f in enumerate(w.F) if f[0] < n1 or w.V[f[0]][1] > -.05]; fo_f = [f for f in w.F if f[0] >= n1 and w.V[f[0]][1] <= -.05]; k0 = len(fo.V); ids = sorted({i for f in fo_f for i in f}); mp = {i: j for j, i in enumerate(ids)}; fo.add([w.V[i] for i in ids], [w.N[i] for i in ids], [w.C[i] for i in ids], [w.U[i] for i in ids], [tuple(mp[i] for i in f) for f in fo_f]); w.F = [w.F[i] for i in keep]
    for q in (hl, hr): rub(q, 0, SILVER, .6)
    return [('Metal', m), ('Wood', w), ('Metal_Barrels', br), ('Wood_Fore', fo), ('Metal_HammerL', hl), ('Metal_HammerR', hr), ('Metal_Lever', lv)], (0, -.732, Z), dict(Barrels=(0, -.1800, .0310), HammerL=(.0215, -.0440, .0590), HammerR=(-.0215, -.0440, .0590), Lever=(0, -.0720, .0750))

# ---------------------------------------------------------------- textured guns from Poly Haven (see third_party/README.md)
class Store:
    """A model kept as plain arrays. Its barrel points along +X; here that becomes -Y, and `at` becomes the grip."""
    def __init__(s, file, at): s.z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'third_party', 'polyhaven', file + '.npz')); s.at = np.array(at, float)
    def turn(s, P, move=(0, 0, 0)): P = np.asarray(P, float) + move - s.at; return np.c_[P[:, 1], -P[:, 0], P[:, 2]]
    def point(s, p): return tuple(s.turn([p])[0])
    def put(s, name, move=(0, 0, 0), only=None):
        """only(centre of a triangle) -> bool picks part of a mesh."""
        V, N, U, F = (s.z[f'{name}.{k}'] for k in 'VNUF'); b = Build(1)
        if only is not None: F = F[np.array([bool(only(c)) for c in V[F].mean(1)])]; used = np.unique(F); re = -np.ones(len(V), int); re[used] = np.arange(len(used)); V, N, U, F = V[used], N[used], U[used], re[F]
        return b.add(s.turn(V, move), np.c_[N[:, 1], -N[:, 0], N[:, 2]], np.ones((len(V), 3)), U, F)

def grown(parts, muzzle, pivots, k):
    """The whole gun a little larger: what looks right in a hand is not what a ruler says."""
    for _, b in parts: b.V = [np.asarray(v, float) * k for v in b.V]
    return parts, tuple(np.asarray(muzzle, float) * k), {n: tuple(np.asarray(v, float) * k) for n, v in pivots.items()}
PISTOL = 1.17
def pistol():
    """Service pistol. The slide runs back 34 mm; the magazine drops along the slope of the grip."""
    g = Store('service_pistol', (.005, 0, .012)); return grown([('Tex_Body', g.put('pistol')), ('Tex_Slide', g.put('slide')), ('Tex_Hammer', g.put('hammer')), ('Tex_Trigger', g.put('trigger')), ('Tex_Magazine', g.put('magazine_loaded', (.1, 0, 0)))], g.point((.1745, 0, .0605)), dict(Slide=g.point((0, 0, .061)), Hammer=g.point((-.029, 0, .0494)), Trigger=g.point((.0512, 0, .0358)), Magazine=g.point((0, 0, 0))), PISTOL)

def sniper():
    """Bolt-action hunting rifle with a long scope of our own on a side mount."""
    g = Store('bolt_action_rifle', (-.338, 0, -.020)); mag = lambda c: -.2412 < c[0] < -.1600 and c[2] < -.0085; m, q = Build(91), Build(92); Z, X = .1200, .0; BLACK = np.array((.020, .021, .024))
    # scope: eyepiece, tube, turret block, objective bell
    prof = [(.0170, -.0480), (.0194, -.0478), (.0202, -.0460), (.0202, -.0250), (.0196, -.0240), (.0196, -.0215), (.0202, -.0205), (.0202, .0060), (.0190, .0110), (.0150, .0200), (.0130, .0235), (.0130, .1900), (.0150, .1980), (.0215, .2300), (.0230, .2360), (.0230, .2840), (.0236, .2850), (.0236, .2925), (.0226, .2935), (.0212, .2930), (.0208, .2800), (0, .2800)]
    n0 = len(m.V); turned(m, prof, Z, BLACK * 1.5, 40, X); turned(m, [(0, -.0440), (.0172, -.0440), (.0172, -.0480)][::-1], Z, DARK, 32, X)
    for i in range(30): a = i * math.pi / 15; m.box((X + math.cos(a) * .0202, .0150, Z + math.sin(a) * .0202), (.0007, .0085, .0011), BLACK, R(0, -math.degrees(a), 0), bev=.0003, a=0)       # the ring that turns the zoom
    for i in range(36): a = i * math.pi / 18; m.box((X + math.cos(a) * .0232, -.2620, Z + math.sin(a) * .0232), (.0005, .0100, .0010), BLACK, R(0, -math.degrees(a), 0), bev=.0003, a=0)
    turned(m, [(.0131, .0930), (.0164, .0940), (.0164, .1220), (.0131, .1230)], Z, BLACK * 1.3, 24, X)
    for d, rot in (((0, 0, 1), R()), ((-1, 0, 0), R(0, -90, 0))):                                                         # windage and elevation turrets, knurled, with a coin slot
        o = np.array((X, -.1080, Z)) + np.array(d) * .0150; m.lathe([(.0088, 0), (.0088, .0030), (.0102, .0036), (.0102, .0110), (.0094, .0120), (0, .0120)], o, BLACK * 1.6, seg=28, rot=rot, a=0); [m.lathe([(.0016, .0036), (.0016, .0108)], o + rot @ np.array((math.cos(a) * .0099, math.sin(a) * .0099, 0)), BLACK, seg=6, rot=rot, a=0) for a in np.arange(20) * math.pi / 10]; m.box(o + rot @ np.array((0, 0, .0121)), (.0070, .0009, .0003) if d[2] else (.0003, .0070, .0009), DARK, bev=.0001, a=0); [m.box(o + rot @ np.array((math.cos(a) * .0091, math.sin(a) * .0091, .0018)), (.0004, .0004, .0010), np.array((.75, .72, .62)), bev=.0001, a=0) for a in np.arange(16) * math.pi / 8]
    # rings on two arms that rise from a plate on the left of the receiver
    for y in (-.0700, -.1500):
        turned(m, [(.0131, -y - .0070), (.0166, -y - .0066), (.0166, -y + .0066), (.0131, -y + .0070)], Z, STEEL2 * .9, 28, X)
        for s in (-1, 1): m.box((X + s * .0190, y, Z), (.0040, .0064, .0062), STEEL2 * .9, bev=.0010, a=0); [m.lathe([(.0021, 0), (.0021, .0014), (0, .0018)], (X + s * .0195, y + t, Z + .0060), STEEL, seg=10, a=0) for t in (-.0036, .0036)]
        P = [np.array(p) for p in ((.0190, y, Z - .004), (.0240, y, Z - .016), (.0262, y, Z - .030), (.0258, y, Z - .046))]; m.tube(spline(P, 5), [.0052] * 16, STEEL2 * .8, seg=10, a=0)
    m.box((.0252, -.1100, .0780), (.0030, .0560, .0120), STEEL2 * .8, bev=.0014, a=0); [screw(m, .0282, y, .0780, .0042, STEEL) for y in (-.0660, -.1100, -.1540)]; [m.tube([(.0290, y, .0690), (.0355, y - .010, .0660)], [.0030, .0022], STEEL, seg=8, a=0) for y in (-.0880, -.1320)]; rub(m, n0, SILVER, .32)
    turned(q, [(.0208, .2860), (.0150, .2878), (0, .2886)], Z, np.array((.055, .030, .110)), 32, X); q.lathe([(0, .0435), (.0150, .0442), (.0171, .0452)][::-1], (X, 0, Z), np.array((.030, .050, .075)), seg=28, rot=R(-90), a=0)
    return [('Tex_Body', g.put('body', only=lambda c: not mag(c))), ('Tex_Magazine', g.put('body', only=mag)), ('Tex_Bolt', g.put('bolt')), ('Tex_Sleeve', g.put('sleeve')), ('Tex_Trigger', g.put('trigger')), ('Wrap', g.put('wrap')), ('Metal_Scope', m), ('Glow', q)], g.point((.5965, 0, .0507)), dict(Bolt=g.point((-.2371, 0, .0507)), Sleeve=g.point((-.2371, 0, .0507)), Magazine=g.point((-.2007, 0, -.0150)), Trigger=g.point((-.2880, 0, .0050)))

# ---------------------------------------------------------------- the hidden rifle: drum-fed, finned barrel, foregrip
def thunder():
    m, w, dr, rk, tr = Build(93), Build(94), Build(95), Build(96), Build(97); Z = .0660; DY, DZ = -.1420, -.0180
    # receiver: a milled box, rounded on top, with a grip frame below
    n0 = len(m.V); plate(m, [(.0900, .0370, .004), (.0900, .0800, .010), (.0780, .0895, .008), (-.2050, .0895, .004), (-.2050, .0300, .003), (-.0720, .0300, .003), (-.0640, .0260, .004), (.0600, .0260, .006)], .0190, STEEL, bev=.0045, res=4)
    plate(m, [(.0620, .0290, .004), (-.0700, .0290, .003), (-.0700, .0180, .003), (-.0660, .0060, .006), (-.0100, .0060, .004), (.0020, -.0060, .006), (.0320, -.0060, .006), (.0340, .0100, .010), (.0620, .0180, .006)], .0125, STEEL, bev=.0025)
    m.tube(spline([(0, -.0690, .0100), (0, -.0710, -.0030), (0, -.0600, -.0170), (0, -.0390, -.0200), (0, -.0160, -.0140), (0, -.0080, .0020)], 6), .0034, STEEL, seg=10, a=0); plate(tr, [(-.0310, .0160, .002), (-.0370, .0080, .005), (-.0440, -.0050, .008), (-.0480, -.0115, .002), (-.0440, -.0125, .002), (-.0370, -.0040, .008), (-.0300, .0050, .005), (-.0240, .0130, .003)], .0036, STEEL2, bev=.0014)
    # ejection port on the right, the bolt inside it, and the slot for the cocking knob on top
    m.box((-.0186, -.1180, .0700), (.0010, .0260, .0080), DARK, bev=.0004, a=0); rk.box((-.0183, -.1180, .0700), (.0010, .0240, .0068), SILVER * .8, bev=.0004, a=0); rk.lathe([(0, 0), (.0028, 0), (.0028, .0004)], (-.0195, -.1370, .0700), DARK, seg=10, rot=R(0, -90), a=0)
    m.box((0, -.1080, .0897), (.0040, .0640, .0006), DARK, bev=.0002, a=0); rk.lathe([(.0036, 0), (.0036, .0060), (.0092, .0080), (.0104, .0110), (.0104, .0150), (.0092, .0175), (0, .0182)], (0, -.1500, .0890), STEEL2, seg=24, a=0); rk.box((0, -.1500, .1035), (.0016, .0110, .0050), DARK, bev=.0004, a=0)
    # rear sight: folding ladder between two ears
    [plate(m, [(.0740, .0880, .001), (.0520, .0880, .001), (.0540, .1010, .004), (.0640, .1030, .004), (.0740, .0980, .004)], .0012, STEEL, x=s * .0088, bev=.0005) for s in (-1, 1)]; m.box((0, .0600, .0925), (.0080, .0150, .0024), STEEL2, R(4), bev=.0008); m.lathe([(.0022, -.0010), (.0050, -.0010), (.0050, .0010), (.0022, .0010)], (0, .0520, .0990), STEEL2, seg=20, rot=R(90), a=0)
    # selector levers, screws, maker's lines
    for y, a in ((-.0160, 35), (.0260, -20)): m.lathe([(.0056, 0), (.0056, .0022), (0, .0028)], (.0188, y, .0420), STEEL2, seg=18, rot=R(0, 90), a=0); m.box((.0214, y - .0070 * math.cos(math.radians(a)), .0420 + .0070 * math.sin(math.radians(a))), (.0010, .0080, .0022), STEEL2, R(-a), bev=.0008)
    [screw(m, s * .0190, y, z, .0034) for s in (-1, 1) for y, z in ((.0720, .0480), (-.0560, .0400), (-.1900, .0420))]
    for s in (-1, 1): [m.box((s * .01905, .0480 - k * .0052, .0640), (.0002, .0016 if k % 3 else .0004, .0018), DARK, bev=.00005, a=0) for k in range(12)]; [m.box((s * .01905, .0440 - k * .0052, .0575), (.0002, .0015 if k % 4 else .0005, .0014), DARK, bev=.00005, a=0) for k in range(9)]
    # barrel: cooling fins, then a slotted compensator with the front sight
    turned(m, [(.0150, .2040), (.0150, .2100), (.0118, .2120)], Z, STEEL2, 28)
    for i in range(23): z = .2130 + i * .0062; r = .0170 - i * .00016; turned(m, [(.0112, z), (r, z + .0008), (r, z + .0028), (.0112, z + .0036)], Z, STEEL, 28)
    turned(m, [(.0112, .3560), (.0112, .3600), (.0092, .3640), (.0088, .4750), (.0122, .4770), (.0126, .4790), (.0126, .5340), (.0118, .5360), (.0084, .5362), (.0074, .5350), (.0074, .5000), (0, .5000)], Z, STEEL, 28); [m.box((0, -.4880 - i * .0110, Z + .0118), (.0088, .0022, .0016), DARK, bev=.0005, a=0) for i in range(4)]
    plate(m, [(-.5000, Z + .0110, .001), (-.5260, Z + .0110, .001), (-.5240, Z + .0310, .003), (-.5180, Z + .0310, .003)], .0014, STEEL, bev=.0005); m.lathe([(0, -.0016), (.0016, 0), (0, .0016)], (0, -.5208, Z + .0312), BRASS, seg=10, a=0)
    m.tube([(0, -.2050, .0420), (0, -.3300, .0440)], .0052, STEEL2, seg=12, a=0)
    # drum: two dished plates with ribs, a rim, the winding key in front
    turned(dr, [(0, -DY - .0265), (.0180, -DY - .0265), (.0220, -DY - .0245), (.0560, -DY - .0235), (.0640, -DY - .0215), (.0676, -DY - .0170), (.0676, -DY - .0120), (.0662, -DY - .0110), (.0662, -DY + .0110), (.0676, -DY + .0120), (.0676, -DY + .0170), (.0640, -DY + .0215), (.0560, -DY + .0235), (.0220, -DY + .0245), (.0180, -DY + .0265), (0, -DY + .0265)], DZ, STEEL2 * .8, 52)
    for f in (-1, 1):
        for i in range(8): a = i * math.pi / 4 + .39; dr.box((math.cos(a) * .0400, DY + f * .0240, DZ + math.sin(a) * .0400), (.0150, .0014, .0026), STEEL2, R(0, -math.degrees(a), 0), bev=.0009, a=0)
        turned(dr, [(.0480, -DY + f * .0236 - .0010), (.0496, -DY + f * .0236), (.0480, -DY + f * .0236 + .0010)], DZ, STEEL, 44)
    dr.lathe([(.0110, 0), (.0110, .0030), (.0060, .0050), (.0060, .0080), (0, .0084)], (0, DY - .0262, DZ), BRASS, seg=22, rot=R(90), a=0); dr.box((0, DY - .0375, DZ), (.0190, .0018, .0050), STEEL2, R(0, 24, 0), bev=.0012, a=0); dr.box((0, DY, DZ + .0640), (.0120, .0170, .0080), STEEL2 * .8, bev=.0020, a=0); [dr.lathe([(.0018, 0), (0, .0008)], (math.cos(a) * .0600, DY - .0228, DZ + math.sin(a) * .0600), SILVER, seg=8, rot=R(90), a=0) for a in np.arange(12) * math.pi / 6]
    # walnut: grip with finger grooves, foregrip, stock
    def grooves(S, rate, off, hi, lo, deep): G = [deep * (1 + math.sin(z * rate + off)) * float(H.smooth(hi, hi - .014, z) * H.smooth(lo, lo + .014, z)) for _, z, *_ in S]; return [(y + g * .5, z, a, h - g * .5, e, t) for g, (y, z, a, h, e, t) in zip(G, S)]
    back = ease([(.0060, .0080, .0130, .0180, 2.6, 80), (.0100, -.0120, .0150, .0180, 2.4, 78), (.0160, -.0400, .0160, .0195, 2.4, 78), (.0225, -.0680, .0166, .0215, 2.4, 78), (.0265, -.0860, .0172, .0235, 2.5, 78), (.0275, -.0915, .0150, .0215, 2.5, 78)], 7); loft(w, grooves(back, 250, .6, -.004, -.076, .0016), WALNUT, 32, wood)
    fore = ease([(-.2930, .0360, .0140, .0210, 2.6, 86), (-.2910, .0200, .0160, .0200, 2.4, 84), (-.2870, -.0100, .0168, .0205, 2.3, 82), (-.2820, -.0380, .0170, .0215, 2.3, 82), (-.2790, -.0560, .0176, .0230, 2.4, 82), (-.2785, -.0615, .0150, .0205, 2.5, 82)], 7); loft(w, grooves(fore, 235, 1.4, .012, -.048, .0017), WALNUT, 32, wood); loft(m, [(-.2700, .0430, .0130, .0070, 3), (-.3180, .0440, .0130, .0070, 3)], STEEL2, 20)
    stock = ease([(.0800, .0480, .0150, .0190, 2.6, -8), (.1100, .0420, .0160, .0210, 2.4, -10), (.1500, .0320, .0180, .0270, 2.3, -10), (.2100, .0180, .0200, .0390, 2.4, -6), (.2700, .0070, .0206, .0500, 2.5, -3), (.3050, .0030, .0200, .0550, 2.6, 0)], 6); loft(w, stock, WALNUT, 32, wood); loft(m, [(.3045, .0030, .0194, .0545, 2.6), (.3065, .0030, .0204, .0556, 2.6), (.3110, .0030, .0204, .0556, 2.6), (.3125, .0030, .0170, .0520, 2.6)], STEEL2, 32)
    chk = Build(98); [checker(chk, w, s, Panel((.1500, .0320), .0300, .0110, math.radians(-12)), WALNUT * .62, .0026, .0006, .18) for s in (-1, 1)]; w.add(chk.V, chk.N, chk.C, chk.U, chk.F)
    for b in (m, dr, rk): rub(b, 0, SILVER, .42)
    return [('Metal', m), ('Wood', w), ('Metal_Magazine', dr), ('Metal_Slide', rk), ('Metal_Trigger', tr)], (0, -.5370, Z), dict(Magazine=(0, DY, DZ), Slide=(0, -.1500, .0890), Trigger=(0, -.0300, .0130))

# ---------------------------------------------------------------- trackers: a rugged handheld receiver with a screen, one for monkeys and one for the hidden rifle
def tracker(body, trim):
    def f():
        m, g, c = Build(101), Build(102), Build(103); B, T = np.array(body), np.array(trim); D = .0150
        plate(m, [(-.0720, -.0370, .010), (.0560, -.0370, .010), (.0720, -.0300, .012), (.0720, .0300, .012), (.0560, .0370, .010), (-.0720, .0370, .010)], D, B, bev=.0050, res=4, warp=lambda v: np.array((v[2], v[0], v[1])))
        for s in (-1, 1): m.box((s * .0372, 0, -.0060), (.0030, .0110, .0520), np.array(RUBBER) * 1.2, bev=.0022, a=0); [m.box((s * .0400, 0, -.0440 + i * .0095), (.0010, .0095, .0022), np.array(RUBBER), bev=.0006, a=0) for i in range(9)]
        m.box((0, .0140, .0200), (.0305, .0022, .0370), DARK * 2, bev=.0016, a=0); [m.box((x, .0158, .0200 + z), h, T, bev=.0008, a=0) for x, z, h in ((0, .0350, (.0300, .0014, .0020)), (0, -.0350, (.0300, .0014, .0020)), (.0286, 0, (.0020, .0014, .0360)), (-.0286, 0, (.0020, .0014, .0360)))]
        g.add([(.0262, .01640, -.0122), (-.0262, .01640, -.0122), (-.0262, .01640, .0522), (.0262, .01640, .0522)], [(0, 1, 0)] * 4, [(1, 1, 1)] * 4, [(1, 0), (0, 0), (0, 1), (1, 1)], [(0, 1, 2, 3)])
        for x, z, r, k in ((0, -.0350, .0092, T), (-.0215, -.0300, .0050, np.array((.10, .11, .12))), (.0215, -.0300, .0050, np.array((.10, .11, .12))), (-.0170, -.0520, .0046, np.array((.55, .07, .04))), (.0170, -.0520, .0046, np.array((.10, .11, .12)))): m.lathe([(r, 0), (r, .0022), (r * .8, .0032), (0, .0034)], (x, .0148, z), k, seg=22, rot=R(-90), a=0)
        for a in range(4): t = a * math.pi / 2; m.box((math.cos(t) * .0066, .0184, -.0350 + math.sin(t) * .0066), (.0012, .0004, .0012), DARK, bev=.0002, a=0)
        m.lathe([(.0072, .0690), (.0084, .0720), (.0084, .0800), (.0070, .0815), (.0058, .0830), (.0052, .1260), (.0060, .1290), (.0054, .1330), (0, .1345)], (.0230, -.0020, 0), np.array(RUBBER) * 1.2, seg=20, a=0); [m.lathe([(.0058, z), (.0062, z + .0010), (.0058, z + .0020)], (.0230, -.0020, 0), np.array(RUBBER), seg=16, a=0) for z in np.arange(.086, .122, .0050)]
        [m.lathe([(.0026, 0), (.0026, .0008), (0, .0010)], (x, .0148, z), STEEL2, seg=10, rot=R(-90), a=0) for x in (-.0310, .0310) for z in (-.0650, .0640)]
        [m.box((x, .0156, -.0635), (.0008, .0008, .0030), DARK, bev=.0003, a=0) for x in np.arange(-.0060, .0061, .0024)]; m.box((-.0220, 0, .0735), (.0050, .0050, .0024), T, bev=.0010, a=0)
        m.tube(spline([(-.0300, 0, -.0720), (-.0330, .002, -.0880), (-.0240, .003, -.1040), (-.0180, .001, -.0890), (-.0270, 0, -.0725)], 6), .0013, np.array((.42, .30, .14)), seg=6, a=0)
        m.box((0, -.0156, .0100), (.0240, .0010, .0300), B * .7, bev=.0008, a=0); [m.box((0, -.0166, .0100 + i * .0100), (.0200, .0006, .0012), DARK, bev=.0002, a=0) for i in range(-2, 3)]
        return [('Metal', m), ('Screen', g)], (0, 0, .02), {}
    return f

# ---------------------------------------------------------------- cartridges: base at the origin, bullet towards -Y
def cartridge():
    c, b = Build(81), Build(82); turned(c, [(0, 0), (.0021, 0), (.0021, .0003)], 0, SILVER, 16); turned(c, [(.0021, .0002), (.0058, .0002), (.0060, .0005), (.0060, .0011), (.0049, .0014), (.0049, .0019), (.0052, .0022), (.0051, .0290), (.0046, .0290), (.0046, .0230), (0, .0230)], 0, BRASS, 24)
    turned(b, [(.0047, .0270), (.0047, .0310), (.0044, .0345), (.0036, .0378), (.0022, .0398), (0, .0404)], 0, np.array((.52, .22, .09)), 22); return [('Metal_Case', c), ('Metal_Bullet', b)], (0, 0, 0), {}
def shell():
    c, b = Build(83), Build(84); turned(c, [(0, 0), (.0030, 0), (.0030, .0004)], 0, SILVER, 16); turned(c, [(.0030, .0003), (.0098, .0003), (.0101, .0007), (.0101, .0016), (.0091, .0020), (.0092, .0130), (.0089, .0134)], 0, BRASS, 28)
    turned(b, [(.0089, .0125), (.0089, .0560), (.0084, .0578), (.0066, .0584), (.0060, .0566), (0, .0560)], 0, np.array((.56, .045, .030)), 28); [b.box((0, -.0586, 0), (.0062, .0003, .00035), np.array((.25, .02, .015)), R(0, a, 0), bev=.0001) for a in (0, 60, 120)]; [turned(b, [(.0089, z), (.00915, z + .0004), (.0089, z + .0008)], 0, np.array((.50, .04, .028)), 24) for z in np.arange(.018, .050, .0032)]; return [('Metal_Case', c), ('Hull', b)], (0, 0, 0), {}

def short_round():
    """For the pistol and the drum."""
    c, b = Build(85), Build(86); turned(c, [(0, 0), (.0017, 0), (.0017, .0003)], 0, SILVER, 14); turned(c, [(.0017, .0002), (.0046, .0002), (.0048, .0005), (.0048, .0011), (.0041, .0015), (.0041, .0020), (.0048, .0024), (.0047, .0190), (.0043, .0190), (.0043, .0150), (0, .0150)], 0, BRASS, 22)
    turned(b, [(.0044, .0180), (.0044, .0210), (.0040, .0245), (.0030, .0278), (.0016, .0292), (0, .0296)], 0, np.array((.52, .22, .09)), 20); return [('Metal_Case', c), ('Metal_Bullet', b)], (0, 0, 0), {}
def long_round():
    c, b = Build(87), Build(88); turned(c, [(0, 0), (.0024, 0), (.0024, .0003)], 0, SILVER, 14); turned(c, [(.0024, .0002), (.0070, .0002), (.0072, .0006), (.0072, .0014), (.0061, .0020), (.0062, .0400), (.0044, .0460), (.0043, .0530), (.0039, .0530), (.0039, .0480), (0, .0480)], 0, BRASS, 24)
    turned(b, [(.0040, .0500), (.0040, .0580), (.0034, .0670), (.0021, .0740), (.0008, .0765), (0, .0768)], 0, np.array((.52, .22, .09)), 20); return [('Metal_Case', c), ('Metal_Bullet', b)], (0, 0, 0), {}

# ---------------------------------------------------------------- hunting knife: drop point, hollow ground, walnut on a full tang
def knife():
    """Blade towards -Y, edge down. Origin = middle of the handle."""
    m, w = Build(31), Build(32); BLADE, HONED = np.array((.46, .47, .50)), np.array((.95, .97, 1.0)); y0, y1, n = -.0600, -.2420, 46; V, C, F = [], [], []; K = 9
    for i in range(n + 1):
        t = i / n; y = y0 + (y1 - y0) * t; spine_ = .0135 - .0012 * t - .0145 * max(0, (t - .62) / .38) ** 1.9; belly = -.0150 - .0022 * math.sin(math.pi * min(t / .72, 1)) + .0142 * max(0, (t - .60) / .40) ** 2.3; belly = min(belly, spine_ - .0002); h = spine_ - belly; th = .0023 * (1 - .55 * t ** 1.6) * min(1, h / .012 + .05); fu = .0009 * min(1, max(0, (t - .05) / .06)) * min(1, max(0, (.62 - t) / .10)); sw = min(1, max(0, (t - .60) / .06))        # fuller; swedge towards the point
        side = [(th * (.80 - .55 * sw), 0, BLADE * .9), (th * (1 - .10 * sw), .055 + .12 * sw, BLADE), (th, .20, BLADE), (th - fu, .29, BLADE * (1 - .45 * fu / .0009)), (th, .38, BLADE), (th * .98, .50, BLADE * 1.1), (th * .46, .80, BLADE * 1.25), (th * .17, .95, BLADE * 1.35), (0, 1, HONED)]
        for x, k, c in side: V.append((x, y, spine_ - h * k)); C.append(c)
        for x, k, c in side: V.append((-x, y, spine_ - h * k)); C.append(c)
    R2 = 2 * K
    for i in range(n):
        for j in range(K - 1): a, b_ = i * R2 + j, i * R2 + j + 1; F.append((a, a + R2, b_ + R2, b_)); a, b_ = a + K, b_ + K; F.append((a, b_, b_ + R2, a + R2))
        F.append((i * R2, i * R2 + K, (i + 1) * R2 + K, (i + 1) * R2))
    Va = np.array(V); q = sum((np.cross(Va[f[1]] - Va[f[0]], Va[f[2]] - Va[f[0]])[0]) for f in F if Va[f[0]][0] > .0005)
    if q < 0: F = [f[::-1] for f in F]
    P, N, G = soft(V, F, 13); at = {tuple(np.round(v, 7)): c for v, c in zip(V, C)}; m.add(P, N, [at[tuple(np.round(p, 7))] for p in P], [(0, 0)] * len(P), G)
    n0 = len(m.N); loft(m, [(-.0545, -.0010, .0085, .0205, 2.6), (-.0560, -.0014, .0098, .0225, 2.6), (-.0595, -.0016, .0098, .0232, 2.6), (-.0612, -.0014, .0082, .0215, 2.6)], BRASS * .9, 36); rub(m, n0, BRASS, 1.5)                    # guard
    tang = [(-.0550, .0128, .002), (-.020, .0142, .02), (.020, .0128, .02), (.0560, .0150, .006), (.0610, .0050, .006), (.0585, -.0150, .006), (.030, -.0118, .02), (.004, -.0152, .02), (-.026, -.0112, .02), (-.0550, -.0142, .002)]; n0 = len(m.N); plate(m, tang, .0017, STEEL2 * 1.7, holes=([(.0500 + .0030 * math.cos(a), -.001 + .0030 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)],), bev=.0004)
    prof = [(-.0540, -.0006, .0086, .0122), (-.0440, .0008, .0098, .0124), (-.0260, .0014, .0106, .0118), (-.0060, -.0004, .0120, .0138), (.0100, -.0002, .0122, .0136), (.0280, .0004, .0108, .0114), (.0440, .0000, .0112, .0130), (.0540, .0002, .0104, .0138), (.0588, -.0004, .0068, .0118)]
    for s in (1, -1): sec = ease([(y, z, x, h, 2.35) for y, z, x, h in prof], 4); n1 = len(w.V); loft(w, sec, WALNUT, 34, grain=wood); V2 = np.array(w.V[n1:]); keep = V2[:, 0] * s < .0018; V2[keep, 0] = .0018 * s; w.V[n1:] = [tuple(v) for v in V2]                     # one scale on each side, the tang between them
    for y in (-.0400, .0060, .0360):
        for s in (1, -1): hit, nn = onto(w, s, y, .0002); m.lathe([(.0030, 0), (.0029, .0006), (.0024, .0009), (0, .0010)], hit - np.array((s * .0003, 0, 0)), BRASS, seg=16, rot=R(0, 90 * s, 0), a=.03)
    for s in (1, -1): m.lathe([(.0022, 0), (.0024, .0010), (.0036, .0011), (.0038, .0002)], (s * .0098, .0500, -.001), BRASS * .8, seg=18, rot=R(0, 90 * s, 0), a=.03)       # lanyard hole
    return [('Metal', m), ('Wood', w)], (0, -.2415, .0005), {}

# ---------------------------------------------------------------- ranger's flashlight, lens towards -Y
def flashlight():
    m, g = Build(25), Build(26); GREEN, CREAM = np.array((.045, .115, .070)), np.array((.62, .53, .36)); q = lambda *p: list(p)
    turned(m, q((0, -.0980), (.0120, -.0980), (.0160, -.0955), (.0166, -.0900), (.0166, -.0740), (.0158, -.0725)), 0, BRASS, 32); turned(m, q((.0158, -.0730), (.0164, -.0710), (.0164, .0600), (.0158, .0620)), 0, GREEN, 32)
    for i in range(11): z = -.058 + i * .0092; turned(m, q((.0160, z - .0024), (.0173, z - .0012), (.0173, z + .0012), (.0160, z + .0024)), 0, GREEN * .72, 32)                                     # grip rings
    turned(m, q((.0158, .0600), (.0172, .0615), (.0172, .0660), (.0158, .0675)), 0, BRASS, 32); turned(m, q((.0160, .0660), (.0180, .0720), (.0262, .0930), (.0282, .0980), (.0282, .1010)), 0, GREEN, 36); turned(m, q((.0282, .1005), (.0298, .1020), (.0298, .1160), (.0284, .1175), (.0262, .1170), (.0256, .1100)), 0, BRASS, 36)
    turned(m, q((.0258, .1130), (.0170, .1020), (.0060, .0960), (0, .0955)), 0, CREAM * 1.3, 32); turned(g, q((.0257, .1120), (.0160, .1138), (0, .1145)), 0, GLOW, 32)
    m.box((0, -.0480, .0182), (.0062, .0130, .0022), BRASS, bev=.0012); m.box((0, -.0510, .0205), (.0040, .0050, .0018), (.65, .08, .04), bev=.0010); c = Build(27)
    for y in (.0500, -.0300): turned(c, q((.0168, -y - .0050), (.0190, -y - .0046), (.0190, -y + .0046), (.0168, -y + .0050)), 0, STEEL2, 28); c.box((0, y, .0270), (.0090, .0046, .0110), STEEL2, bev=.0014)     # rings that hold it under the shotgun
    return [('Metal', m), ('Glow', g), ('Clamp', c)], (0, -.115, 0), {}

# ---------------------------------------------------------------- hands on each of them
hand = H.Hand(); LIMB = np.array((.034, -.029, -.132)) / np.linalg.norm((.034, -.029, -.132)); FWD = np.array((0, -1., 0))
def rest(left):
    """Hand axes (fingers, palm, thumb) in the hunter's rest pose, as columns."""
    a = LIMB * (1, 1, 1) if left else LIMB * (-1, 1, 1); c = unit(FWD - a * (FWD @ a)); return np.stack([a, np.cross(a, c) if left else np.cross(c, a), c], 1)
def frame(a, b, left):
    a = unit(a); b = np.array(b, float); b = unit(b - a * (a @ b)); return np.stack([a, b, np.cross(b, a) if left else np.cross(a, b)], 1)
M = np.array(((-1, 0, 0), (0, 0, 1), (0, -1, 0)), float)                    # Blender axes to Unity's
def quat(Rb):
    from mathutils import Matrix; q = Matrix((M @ Rb @ M.T).tolist()).to_quaternion(); return [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]

class Grip:
    def __init__(s, name, left, a, b, centre, along, out_, side=0., pose=None, fore=None):
        """The palm sits on centre: that point is `along` from the wrist, `out_` in front of the palm and `side` towards the thumb."""
        s.name, s.left, s.G, s.pose = name, left, frame(a, b, left), pose or {}; s.fore = unit(fore if fore is not None else (.27 if left else -.27, .80, -.54)); s.o = np.array(centre, float) - s.G @ np.array((along, out_, side))
    def place(s, p): return s.o + s.G @ np.asarray(p)
    def verts(s): return s.o + hand.pose(s.pose) @ s.G.T
    def solid(s): return H.Solid(s.verts(), hand.F if np.linalg.det(s.G) > 0 else hand.F[:, ::-1])
    def json(s):
        H0 = rest(s.left); fr = hand.frames(s.pose); return dict(pos=unity(s.o), elbow=unity(s.fore), rot=quat(s.G @ H0.T), fingers=[v for f in H.FINGERS for k in range(3) for v in quat(H0 @ fr[f, k][0] @ H0.T)])

def solid_of(parts): V, F = [], []; [(F.extend([tuple(i + len(V) for i in f) for f in b.F]), V.extend(b.V)) for n, b in parts if n != 'Clamp']; return H.Solid(V, F)
# ==== holds: a rough start for each hand, then grips.settle presses palm and fingers onto the real surface
import grips as GR
skin = GR.Skin(hand); CURL = dict(thumb=(0, 10, 10, 0, 0), index=(35, 45, 25, 0, 0), middle=(40, 58, 30, 0, 0), ring=(42, 60, 30, 0, 0), pinky=(45, 62, 30, 0, 0)); POINT = dict(CURL, index=(8, 20, 12, 0, 0))
def box(sol, lo, hi): return GR.Field(sol.V, sol.F, lo, hi)
def taken(g, lo, hi): return GR.Field(g.verts(), hand.F if np.linalg.det(g.G) > 0 else hand.F[:, ::-1], lo, hi, solid=False)
def firing(field, g, trigger, thumb, palm=2.2, **k):
    """The hand on the trigger: web high behind the grip, three fingers round the front, thumb along the far side."""
    w = GR.every(palm=palm, skip=('index', 'thumb')); w.update({('index', 0): .4, ('thumb', 0): 1.4, ('thumb', 1): .7, ('thumb', 2): .7}); return GR.settle(skin, field, g, w, {'index': (trigger, 1.), 'thumb': (thumb, .6)}, **k)
def support(field, g, thumb, palm=1.8, much=.6, **k):
    w = GR.every(palm=palm, skip=('thumb',)); w.update({('thumb', 0): .8, ('thumb', 1): .6, ('thumb', 2): .8}); return GR.settle(skin, field, g, w, {'thumb': (thumb, much)}, **k)

def from_(starts, make): return GR.best([(lambda q=q, i=i: make(*q, i + 1)) for i, q in enumerate(starts)])
def two_handed(sol, centre, trigger, thumb, thumb2, slant=-.20):
    lo, hi = (-.075, -.13, -.14), (.075, .10, .10); f = box(sol, lo, hi)
    r = from_([((-.42, -.88, slant), (.86, -.45, .05)), ((-.20, -.95, slant + .1), (.95, -.25, .05)), ((.0, -.97, slant + .2), (.99, -.05, .0))], lambda a, b, n: firing([f], Grip('right', False, a, b, centre, .076, .030, .010, POINT), trigger, thumb, seed=n))
    F = [f, taken(r, lo, hi)]; l = from_([((-.34, -.90, slant - .08), (-.95, .10, .10)), ((-.55, -.80, slant + .1), (-.82, .55, .10)), ((-.45, -.82, slant - .2), (-.90, .30, .10))], lambda a, b, n: support(F, Grip('left', True, a, b, np.array(centre) + (.010, -.024, -.010), .082, .040, -.004, CURL), thumb2, seed=n)); return r, l
def hold_revolver(sol): return two_handed(sol, (0, .014, -.012), (-.004, -.043, .006), (.0175, -.022, .038), (.020, -.058, .030), -.26)
def hold_pistol(sol): return two_handed(sol, (0, .012, -.012), (-.004, -.056, .012), (.0175, -.030, .036), (.018, -.068, .030))
def stocked(sol, wrist, trigger, thumb, fore, thumb2, reach_=.0):
    """A long gun: the right hand takes the wrist of the stock from the side, its own wrist below it and the thumb over the top, the left lies under the fore-end with the fingers up the far side."""
    f = box(sol, (-.12, -.12, -.12), (.09, .24, .12)); r = from_([((.14, -.97, .16), (.98, .14, .02)), ((.20, -.95, .26), (.96, .22, .10)), ((.06, -.99, .06), (.98, .05, .20)), ((.26, -.94, .10), (.94, .26, -.14)), ((.14, -.92, .36), (.97, .16, .06))], lambda a, b, n: firing([f], Grip('right', False, a, b, wrist, .080, .024, .012, dict(POINT, middle=(52, 66, 34, 0, 0), ring=(56, 68, 36, 0, 0), pinky=(58, 68, 36, 0, 0)), fore=(-.24, .72, -.65)), trigger, thumb, palm=4.2, seed=n, wrist=38, shift=.036, rounds=9000))
    c = np.array(fore, float); f = box(sol, c - (.09, .12, .09), c + (.09, .16, .09)); l = from_([((-.66, -.74, .08), (.10, -.05, 1)), ((-.55, -.80, .22), (-.25, .10, 1)), ((-.75, -.60, .22), (.0, .20, 1))], lambda a, b, n: support([f], Grip('left', True, a, b, c, .076, .032, .0, CURL), thumb2, seed=n)); return r, l
def hold_shotgun(sol): return stocked(sol, (0, .036, .018), (-.004, -.050, .008), (.0165, -.008, .044), (0, -.262, .038), (.0262, -.300, .050))
def hold_sniper(sol): return stocked(sol, (0, .040, .010), (-.004, -.052, .008), (.0165, -.006, .040), (0, -.300, .036), (.0240, -.338, .050))
def hold_thunder(sol):
    f = box(sol, (-.085, -.11, -.14), (.085, .20, .10)); r = from_([((-.42, -.88, -.24), (.86, -.45, .05)), ((-.10, -.95, -.10), (.97, -.12, .05)), ((.10, -.95, .0), (.98, .08, .0))], lambda a, b, n: firing([f], Grip('right', False, a, b, (0, .014, -.030), .076, .030, .010, POINT), (-.004, -.044, .000), (.0200, -.026, .018), seed=n))
    f = box(sol, (-.09, -.37, -.13), (.16, -.08, .09)); l = from_([((-.62, -.68, .35), (-.72, .68, .0)), ((-.80, -.50, .30), (-.52, .84, .0)), ((-.50, -.80, .10), (-.84, .52, .0))], lambda a, b, n: support([f], Grip('left', True, a, b, (0, -.280, -.016), .076, .030, .006, CURL), (-.020, -.300, .016), seed=n)); return r, l
def hold_knife(sol):
    """A fist round the handle, which crosses the palm from the first finger to the heel; the thumb closes over the far side behind the guard."""
    f = box(sol, (-.10, -.12, -.10), (.10, .12, .10)); w = {**GR.every(palm=1.4, inner=1.2, tips=1.3, skip=('thumb',)), ('thumb', 0): .5, ('thumb', 1): .9, ('thumb', 2): 1.2}
    W = lambda g, n: GR.settle(skin, [f], g, w, {'thumb': ((.0125, -.0340, .0040), .7)}, seed=n, wrist=50, shift=.024, tilt=16)
    return from_([((x, -math.cos(math.radians(a)), -math.sin(math.radians(a))), (.98, y, .06)) for a in (48, 62, 74) for x, y in ((-.12, -.12), (.10, .06))], lambda a, b, n: W(Grip('right', False, a, b, (.002, .006, -.002), .082, .026, .0, dict(CURL, index=(52, 62, 34, 0, 0), middle=(56, 66, 36, 0, 0), ring=(58, 66, 36, 0, 0), pinky=(60, 66, 36, 0, 0)), fore=(-.22, .82, .30)), n)), None
def hold_torch(sol): return None, support([box(sol, (-.08, -.12, -.08), (.08, .12, .08))], Grip('left', True, (-.80, -.60, .06), (.10, 0, 1), (0, .010, 0), .080, .0285, 0, CURL), (.0140, -.044, .0290))
def hold_tracker(sol): return None, support([box(sol, (-.09, -.07, -.14), (.09, .08, .10))], Grip('left', True, (-.80, -.10, .58), (.30, .93, .10), (.006, -.0160, -.034), .078, .022, 0, CURL), (.0330, .0200, -.0120), much=1.)
# ==== end holds

SKIN = [(.93, .72, .62), (.13, .06, .03), (.80, .46, .30), (.03, .02, .015)]
def preview(name, parts, grips, target, dist):
    from wg_sdf import pal_mat, set_colours
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    mats = {}
    for o in bpy.context.scene.objects:
        k = o.name.split('.')[0]; mt = bpy.data.materials.new(k); mt.use_nodes = True; nt = mt.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); pic = 'Wrap' if k == 'Wrap' else name.replace('Weapon_', '').replace('Sniper', 'Rifle') if k.startswith('Tex') else None; at = nt.nodes.new('ShaderNodeTexImage' if pic else 'ShaderNodeVertexColor')
        if pic: at.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets', '_WildGuess', 'Art', 'Textures', 'Guns', pic + '_Color.jpg'))
        else: at.layer_name = 'Col'
        nt.links.new(at.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .34 if k.startswith('Metal') else .42; bs.inputs['Metallic'].default_value = .85 if k.startswith('Metal') else 0; o.data.materials.append(mt)
    views = [(-1, -.25, .30), (1, -.25, .30), (.15, 1, .55)]; shoot(f'{prev}_{name}_bare', target, dist, views, size=(640, 420), lens=60, samples=40); sk = pal_mat('hand', SKIN, rough=.5)
    for g in grips:
        if g is None: continue
        P = g.verts(); F = hand.F if np.linalg.det(g.G) > 0 else hand.F[:, ::-1]; me = bpy.data.meshes.new('h'); me.from_pydata([tuple(p) for p in P], [], [tuple(map(int, f)) for f in F]); me.shade_smooth(); set_colours(me, np.tile((0, 0, 1, 1), (len(P), 1)).astype(float)); o = bpy.data.objects.new('h', me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(sk)
    shoot(f'{prev}_{name}_held', target, dist, views, size=(640, 420), lens=60, samples=40)

info = {}; only = os.environ.get('ONLY')
for name, fn, held, target, dist in (('Weapon_Revolver', revolver, hold_revolver, (0, -.10, .02), .95), ('Weapon_Shotgun', shotgun, hold_shotgun, (0, -.20, .02), 2.4), ('Weapon_Pistol', pistol, hold_pistol, (0, -.05, .0), .75), ('Weapon_Sniper', sniper, hold_sniper, (0, -.25, .04), 3.0), ('Weapon_Thunder', thunder, hold_thunder, (0, -.13, .02), 2.0), ('Weapon_Knife', knife, hold_knife, (0, -.09, 0), .75), ('Tracker_Monkey', tracker((.62, .36, .045), (.055, .060, .070)), hold_tracker, (0, 0, .02), .62), ('Tracker_Rifle', tracker((.060, .110, .120), (.70, .20, .05)), hold_tracker, (0, 0, .02), .62), ('RoundShort', short_round, None, (0, -.02, 0), .14), ('RoundLong', long_round, None, (0, -.04, 0), .30), ('Flashlight', flashlight, hold_torch, (0, -.01, 0), .75), ('Cartridge', cartridge, None, (0, -.02, 0), .16), ('Shell', shell, None, (0, -.03, 0), .22)):
    if only and not any(q in name for q in only.split(',')): continue
    reset(); parts, muzzle, pivots = fn(); print(name, {n: len(b.F) for n, b in parts}); obs = [b.obj(n, ao=not n.startswith(('Tex', 'Wrap', 'Screen')), ground=False, reach=.05, rays=28, strength=.6) for n, b in parts]; export(f'{out}/{name}.fbx', obs); r, l = held(solid_of(parts)) if held else (None, None); info[name] = dict(muzzle=unity(muzzle), pivots={k: unity(v) for k, v in pivots.items()})
    if l: info[name]['left'] = l.json()
    if r: info[name]['right'] = r.json()
    if prev: preview(name, parts, (r, l), target, dist)
relax = dict(index=(14, 20, 10), middle=(19, 25, 13), ring=(23, 28, 15), pinky=(27, 30, 17), thumb=(6, 10, 10)); info['Relaxed'] = {}
for left in (True, False): q = Grip('relaxed', left, (1, 0, 0), (0, 0, 1), (0, 0, 0), 0, 0, pose=relax); info['Relaxed']['left' if left else 'right'] = q.json()
if only: kept = json.load(open(f'{out}/weapons.json')); kept.update({k: v for k, v in info.items() if k != 'Relaxed'}); info = kept
json.dump(info, open(f'{out}/weapons.json', 'w'))
print('WEAPONS DONE')
