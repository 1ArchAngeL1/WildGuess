"""Trees (with climb / swing data), plants, rocks and beach finds. Set ONLY=Name,Name to rebuild some of them."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from wg_env import *
out = sys.argv[sys.argv.index('--') + 1]; prev = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else None
BARK, BARK2, MOSS = np.array((.155, .085, .045)), np.array((.26, .155, .085)), np.array((.13, .22, .035))
GREENS = [((.030, .115, .030), (.26, .46, .055)), ((.020, .110, .055), (.13, .40, .11)), ((.060, .120, .015), (.46, .50, .06))]
ONLY = [n for n in os.environ.get('ONLY', '').split(',') if n]; data = json.load(open(f'{out}/trees.json')) if ONLY else {}; made = []

def tree(name, H, r0, lean, br, tops, green, seed, cards=1.):
    """br: (height, azimuth deg, length, rise) -> main branches a monkey can use."""
    if ONLY and name not in ONLY: return
    reset(); w, l = Build(seed), Build(seed + 50); rs = w.rs; lo, hi = GREENS[green]
    ctrl = [(0, 0, -.6), (0, 0, 0), (lean[0] * .15, lean[1] * .15, H * .25), (lean[0] * .55, lean[1] * .55, H * .55), (lean[0], lean[1], H * .85)]; T = spline(ctrl, 7); z = np.array([p[2] for p in T])
    rad = lambda h: r0 * (1 - .68 * np.clip(h / (H * .85), 0, 1)) + r0 * .95 * np.exp(-np.clip(h, 0, None) / .38); rr = [float(rad(h)) for h in z]
    ring = [BARK * (1 - t) + BARK2 * t for t in np.clip(z / H + .1 * rs.randn(len(z)), 0, 1)]; ring = [c * (1 - m) + MOSS * m for c, m in zip(ring, .75 * np.exp(-np.clip(z, 0, None) / .9))]
    w.tube(T, rr, ring, seg=16, flute=.075, cap=False, uv=3, noise=.03)
    at = lambda h: np.array([np.interp(h, z, [p[i] for p in T]) for i in range(3)])
    for i in range(6):                                                   # buttress roots
        a = i * 1.047 + rs.rand() * .5; d = np.array((math.cos(a), math.sin(a), 0)); L = r0 * (2.2 + rs.rand()); w.tube(spline([d * r0 * .5 + (0, 0, .75), d * r0 * 1.35 + (0, 0, .26), d * L + (0, 0, -.16)], 4), [.17, .17, .16, .15, .14, .12, .10, .08, .05], BARK * .9, seg=7, cap=False)
    info = dict(trunk=[], branches=[]); canopy = at(H * .85) + (0, 0, .4)
    for h in np.linspace(0, H * .85, 10): p = at(h); info['trunk'].append(unity(p) + [round(float(r0 * (1 - .68 * h / (H * .85)) + r0 * .95 * math.exp(-h / .38) * (.6 if h < .1 else 1)), 3)])
    for k, (h, az, L, rise) in enumerate(br):
        a = math.radians(az); d = np.array((math.cos(a), math.sin(a), 0)); sd = np.array((-d[1], d[0], 0)); p0 = at(h); b0 = .155 - .006 * k; wob = (rs.rand() - .5) * .7
        P = spline([p0, p0 + d * L * .33 + sd * wob * .5 + (0, 0, rise * .45), p0 + d * L * .68 + sd * wob * .2 + (0, 0, rise * .75), p0 + d * L - sd * wob * .3 + (0, 0, rise)], 5); R_ = list(np.linspace(b0, .062, len(P))); R_[0] = b0 * 1.7; R_[1] = b0 * 1.3
        w.tube(P, R_, [BARK2 * (1 - .15 * rs.rand()) * .8 + MOSS * .2 for _ in P], seg=9, uv=1)
        u = np.linspace(0, 1, len(P)); info['branches'].append([unity([np.interp(t, u, [p[i] for p in P]) for i in range(3)]) + [round(float(np.interp(t, u, R_)), 3)] for t in np.linspace(.10, .97, 8)])
        tip = P[-1]
        for j, (t, off, up) in enumerate(((.80, .9, .7), (.62, -1.0, .8))):                  # twigs carry the side foliage up and away from the grip
            q = np.array([np.interp(t, u, [p[i] for p in P]) for i in range(3)]); e = q + sd * off + d * .4 + np.array((0, 0, up)); w.tube(spline([q, (q + e) / 2 + (0, 0, .10), e], 3), list(np.linspace(.05, .02, 7)), BARK2, seg=5, cap=False); l.clump(e + (0, 0, .22), (.80, .80, .50), int(15 * cards), .95, lo, hi, centre=canopy - (0, 0, 3))
        l.clump(tip + (0, 0, .48), (1.15, 1.15, .62), int(30 * cards), 1.05, lo, hi, centre=canopy - (0, 0, 3))
        for j in range(2):                                                                  # hanging vines
            t = .35 + .4 * rs.rand(); q = np.array([np.interp(t, u, [p[i] for p in P]) for i in range(3)]); ln = .8 + 1.5 * rs.rand(); vp = [q - (0, 0, i * ln / 4) + (rs.randn(3) * .05 * (i > 0)) for i in range(5)]; n0 = len(l.V); l.tube(vp, .014, (.07, .15, .03), seg=4, cap=False)
            l.U[n0:] = [(.75, .75)] * (len(l.V) - n0)
            for vq in vp[1:]:
                for sg in (1, -1): x = unit(rs.randn(3)) * .10; l.card(vq + x * .8, x, unit(np.cross(x, (0, 1, .3))) * .10, unit(x + (0, 0, .5)), hi, (0, 1))
    for (x, y, zz, r, n) in tops: l.clump(canopy + (x, y, zz), (r, r, r * .62), int(n * cards), 1.45, lo, hi, centre=canopy - (0, 0, 2.5))
    for (x, y, zz, r, n) in tops[1:]: w.tube(spline([at(H * .72), at(H * .80) + np.array((x, y, zz)) * .35, canopy + np.array((x, y, zz)) * .9], 3), list(np.linspace(.14, .05, 7)), BARK2, seg=6, cap=False)
    a, b = w.obj('Wood', reach=1.2, rays=24), l.obj('Leaves', ao=False); lv = np.array(l.V); me = b.data                          # cheap canopy shading: lower, inner cards are darker
    data[name] = info; export(f'{out}/{name}.fbx', [a, b]); made.append(name)
    if prev: pv(a, b, name, H, (.55, -1, .12))

def pv(a, b, name, h, d):
    m = bpy.data.materials.new('v'); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; nt.links.new(at.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .85
    if a: a.data.materials.append(m)
    if b:
        m2 = m.copy(); nt = m2.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(out, '../../Textures/LeafAtlas.png')); mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'GREATER_THAN'; mt.inputs[1].default_value = .4
        nt.links.new(tx.outputs['Alpha'], mt.inputs[0]); nt.links.new(mt.outputs[0], bs.inputs['Alpha']); b.data.materials.append(m2)
    shoot(f'{prev}_{name}', (0, 0, h * .5), h * 2.1, [d], size=(460, 520), lens=50, samples=16)

g = lambda i, a0=0: (a0 + i * 137.5) % 360
tree('Tree_Kapok', 13.5, .52, (.5, -.3), [(3.3, g(0), 4.7, .55), (4.5, g(1), 4.8, .7), (5.7, g(2), 4.5, .6), (6.9, g(3), 4.2, .8), (8.0, g(4), 3.9, .7), (9.0, g(5), 3.5, .8)], [(0, 0, 1.1, 2.5, 95), (1.9, .9, .1, 1.9, 60), (-1.7, 1.2, .0, 1.9, 60), (.2, -2.0, .1, 1.9, 60)], 0, 3)
tree('Tree_Fig', 10.8, .66, (-.4, .4), [(2.9, g(0, 40), 5.3, 1.0), (3.9, g(1, 40), 5.2, 1.1), (5.0, g(2, 40), 5.0, .9), (6.0, g(3, 40), 4.6, .9), (6.9, g(4, 40), 4.0, .9)], [(0, 0, .9, 2.8, 105), (2.2, .4, -.1, 2.0, 62), (-1.2, 1.9, -.1, 2.0, 62), (-1.0, -2.0, -.1, 2.0, 62)], 1, 8)
tree('Tree_Tall', 16.0, .42, (.7, .6), [(4.2, g(0, 80), 4.2, .4), (5.9, g(1, 80), 4.3, .5), (7.5, g(2, 80), 4.0, .5), (9.0, g(3, 80), 3.7, .6), (10.4, g(4, 80), 3.4, .6), (11.6, g(5, 80), 3.0, .6)], [(0, 0, 1.0, 2.1, 80), (1.4, -.8, .0, 1.6, 45), (-1.4, .7, .1, 1.6, 45)], 2, 12)

def plain(name, fn, h, d=(.5, -1, .35), leaf=True, wood=True):
    if ONLY and name not in ONLY: return
    reset(); w, l = Build(7), Build(9); fn(w, l); a = w.obj('Wood', rays=24, reach=.8) if w.V else None; b = l.obj('Leaves', ao=False) if l.V else None; export(f'{out}/{name}.fbx', [o for o in (a, b) if o]); made.append(name)
    if prev: pv(a, b, name, h, d)
def backdrop(w, l):                                                       # cheap tree for the hills outside the map
    w.tube([(0, 0, -.5), (.1, 0, 3), (.2, .1, 8)], [.55, .36, .18], BARK, seg=7, cap=False)
    for c, r, n in (((.2, .1, 9.4), 2.6, 46), ((1.7, .4, 7.8), 2.0, 30), ((-1.5, .8, 7.6), 2.0, 30), ((.0, -1.7, 7.4), 2.0, 30)): l.clump(c, (r, r, r * .75), n, 1.9, *GREENS[0], centre=(0, 0, 6))
plain('Tree_Backdrop', backdrop, 11)
def bush(w, l): [l.clump(c, (r, r, r * .8), n, .62, *GREENS[1], centre=(0, 0, 0)) for c, r, n in (((0, 0, .45), .72, 46), ((.62, .2, .32), .5, 26), ((-.45, .42, .3), .5, 26))]
plain('Bush', bush, 1.2)
def berry(w, l):
    l.clump((0, 0, .5), (.8, .8, .6), 52, .6, *GREENS[2], centre=(0, 0, 0)); 
    for i in range(26): a, z = i * 2.4, 1 - (i + .5) / 30; q = math.sqrt(1 - z * z); w.lathe([(0, -.045), (.036, -.028), (.045, 0), (.036, .028), (0, .045)], (math.cos(a) * q * .84, math.sin(a) * q * .84, .5 + z * .60), (.75, .05, .10), seg=7)
plain('Bush_Berry', berry, 1.2)
def fern(w, l):
    for i in range(13):
        a = i * 2.4; L = .75 + .35 * l.rs.rand(); d = np.array((math.cos(a), math.sin(a), 0)); sd = np.array((-d[1], d[0], 0)); P = [d * L * t + np.array((0, 0, L * (1.05 * t - .95 * t * t))) for t in np.linspace(0, 1, 6)]; V, N, C, U, F = [], [], [], [], []
        for k, p in enumerate(P):
            t = k / 5
            for sg in (-1, 1): V.append(p + sd * sg * .20 * L); N.append(unit(d * .5 + (0, 0, 1))); C.append(np.array((.03, .13, .035)) * (1 - t) + np.array((.20, .44, .08)) * t); U.append((.75 + sg * .245, .005 + .49 * t))
        F = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(5)]; l.add(V, N, C, U, F)
plain('Fern', fern, .8)
def broad(w, l):
    for i in range(9):
        a = i * 2.4; L = .8 + .5 * l.rs.rand(); d = np.array((math.cos(a), math.sin(a), 0)); sd = np.array((-d[1], d[0], 0)); st = d * .22 + np.array((0, 0, .45 + .25 * l.rs.rand())); l.tube([(0, 0, 0), st * (.5, .5, .6), st], .018, (.10, .22, .05), seg=5, cap=False); l.U[-18:] = [(.75, .75)] * 18; V, N, C, U = [], [], [], []
        for k in range(6):
            t = k / 5; p = st + d * L * t * .85 + np.array((0, 0, L * (.55 * t - .85 * t * t)))
            for sg in (-1, 0, 1): V.append(p + sd * sg * .34 * L + (0, 0, .07 * abs(sg) * L)); N.append(unit(d * .4 + (0, 0, 1) - sd * sg * .3)); C.append(np.array((.02, .15, .06)) * (1 - t) + np.array((.10, .42, .13)) * t); U.append((.25 + sg * .245, .505 + .49 * t))
        l.add(V, N, C, U, [q for k in range(5) for q in ((3 * k, 3 * k + 1, 3 * k + 4, 3 * k + 3), (3 * k + 1, 3 * k + 2, 3 * k + 5, 3 * k + 4))])
plain('Plant_Broadleaf', broad, 1.2)
def flowers(col):
    def f(w, l):
        for i in range(9):
            a, r = i * 2.4, .13 * math.sqrt(i); p = np.array((math.cos(a) * r, math.sin(a) * r, 0)); h = .26 + .16 * l.rs.rand(); q = p + (.03, .02, h); n0 = len(l.V); l.tube([p, (p + q) / 2 + (.02, 0, 0), q], .007, (.08, .22, .04), seg=4, cap=False)
            for k in range(6): t = k * math.pi / 3; d = np.array((math.cos(t), math.sin(t), .35)); sd = np.array((-d[1], d[0], 0)) * .026; c = np.array(col) * (.8 + .4 * l.rs.rand()); l.add([q, q + d * .045 - sd, q + d * .085, q + d * .045 + sd], [(0, 0, 1)] * 4, [c * .7, c, c * 1.1, c], [(.75, .75)] * 4, [(0, 1, 2, 3)])
            l.lathe([(0, -.012), (.018, 0), (0, .016)], q + (0, 0, .006), (.95, .62, .06), seg=6)
            for k in range(3): t = k * 2.1 + i; d = np.array((math.cos(t), math.sin(t), .7)) * .13; sd = np.array((-d[1], d[0], 0)) * .16; l.add([p, p + d * .5 - sd, p + d, p + d * .5 + sd], [(0, 0, 1)] * 4, [(.03, .12, .03), (.12, .32, .06), (.2, .42, .08), (.12, .32, .06)], [(.75, .75)] * 4, [(0, 1, 2, 3)])
            l.U[n0:] = [(.75, .75)] * (len(l.U) - n0)
    return f
for n, c in (('Flowers_Pink', (.85, .16, .42)), ('Flowers_Blue', (.16, .26, .85)), ('Flowers_White', (.95, .90, .80))): plain(n, flowers(c), .45)
def shrooms(w, l):
    for x, y, h, r, c in ((0, 0, .26, .17, (.72, .07, .04)), (.20, .10, .17, .11, (.80, .12, .05)), (-.14, .15, .13, .09, (.72, .07, .04)), (.05, -.19, .10, .07, (.85, .20, .07))):
        w.lathe([(r * .30, 0), (r * .24, h * .5), (r * .26, h)], (x, y, 0), (.82, .74, .60), seg=10); w.lathe([(0, h * .92), (r * .9, h * .94), (r, h), (r * .82, h + r * .34), (r * .45, h + r * .58), (0, h + r * .64)], (x, y, 0), c, seg=14)
        for i in range(6): a, q = i * 2.4 + x * 9, r * (.35 + .09 * i); w.lathe([(0, -.01), (r * .13, 0), (0, r * .06)], (x + math.cos(a) * q, y + math.sin(a) * q, h + r * .64 * math.sqrt(max(0, 1 - (q / r) ** 2)) - .004), (.95, .90, .80), seg=6)
plain('Mushrooms', shrooms, .4)
ST = (.27, .27, .27)
plain('Rock_Large', lambda w, l: (w.blob((0, 0, .75), (1.7, 1.35, 1.15), ST, sub=3, top=(.12, .24, .05), seed=3), w.blob((1.5, .5, .3), (.7, .6, .5), ST, top=(.12, .24, .05), seed=5)), 2)
plain('Rock_Flat', lambda w, l: (w.blob((0, 0, .25), (1.5, 1.1, .5), (.30, .28, .25), sub=3, top=(.12, .24, .05), seed=8)), 1)
plain('Rock_Small', lambda w, l: [w.blob(p, r, ST, sub=1, seed=i + 20, top=(.12, .24, .05)) for i, (p, r) in enumerate((((0, 0, .15), (.36, .3, .26)), ((.42, .12, .08), (.2, .17, .14)), ((-.2, .36, .07), (.16, .15, .12))))], .7)
def log(w, l):
    P = spline([(-1.9, 0, .32), (-.6, .05, .33), (.7, -.02, .31), (2.0, .08, .28)], 4); w.tube(P, list(np.linspace(.36, .29, len(P))), [BARK * .9 + MOSS * .35] * len(P), seg=14, flute=.05, tip=(.42, .26, .12)); w.tube([(.5, 0, .5), (.7, .1, .95)], [.10, .07], BARK, seg=7, tip=(.42, .26, .12)); l.clump((-.8, 0, .72), (.4, .25, .12), 14, .35, *GREENS[1])
plain('Log', log, 1.2)
def stump(w, l):
    w.tube([(0, 0, -.2), (0, 0, .12), (0, 0, .34), (.02, 0, .55)], [.62, .48, .40, .39], [BARK + MOSS * .5, BARK, BARK, BARK2], seg=16, flute=.07, tip=(.46, .30, .15)); [w.tube([(math.cos(a) * .3, math.sin(a) * .3, .16), (math.cos(a) * .62, math.sin(a) * .62, .04), (math.cos(a) * .9, math.sin(a) * .9, -.08)], [.13, .10, .04], BARK, seg=6, cap=False) for a in (0, 1.3, 2.6, 3.9, 5.2)]
plain('Stump', stump, 1)
# ---- the coast
def palm(name, H, lean, seed):
    """Coconut palm. Its five stoutest fronds can be climbed onto and swung from like branches."""
    if ONLY and name not in ONLY: return
    reset(); w, l = Build(seed), Build(seed + 1); rs = w.rs; PB, PB2 = np.array((.30, .21, .13)), np.array((.19, .125, .075)); lo, hi = np.array((.035, .150, .045)), np.array((.30, .50, .075))
    T = spline([(0, 0, -.7), (0, 0, 0), (lean * .30, 0, H * .30), (lean * .72, .05, H * .66), (lean, .05, H)], 14); z = np.array([p[2] for p in T]); r0 = .17; rad = lambda h: r0 * (1 - .34 * np.clip(h / H, 0, 1)) + .15 * np.exp(-np.clip(h, 0, None) / .35)
    w.tube(T, [float(rad(h)) * (1.07 if i % 2 else .95) for i, h in enumerate(z)], [PB if i % 2 else PB2 for i in range(len(T))], seg=13, uv=2, cap=False)                      # ringed bark
    at = lambda h: np.array([np.interp(h, z, [p[i] for p in T]) for i in range(3)]); crown = at(H); info = dict(trunk=[unity(at(h)) + [round(float(rad(h)) * 1.04, 3)] for h in np.linspace(0, H, 10)], branches=[])
    w.lathe([(.10, -.35), (.19, -.18), (.20, .06), (.12, .24), (0, .32)], crown, PB2, seg=12)
    for i in range(5): a = i * 1.26 + .4; w.blob(crown + np.array((math.cos(a) * .23, math.sin(a) * .23, -.20 - .06 * (i % 2))), (.125, .125, .145), (.23, .13, .06) if i % 2 else (.20, .28, .06), sub=1, amp=.03, seed=i)
    n = 17
    for i in range(n):
        big = i < 5; a = (i * 72 + 10 if big else i * 137.5 + 30) * math.pi / 180; d = np.array((math.cos(a), math.sin(a), 0)); sd = np.array((-d[1], d[0], 0)); L = 3.5 if big else 2.7 + .7 * rs.rand(); up = .62 if big else (1.45 - 1.75 * (i - 5) / (n - 6)); drop = .92 if big else 1.02
        base = crown + (0, 0, -.30 if big else .06); P = [base + d * L * (t - .10 * t * t) + np.array((0, 0, L * (up * .62 * t - drop * .62 * t * t))) for t in np.linspace(0, 1, 10)]; w.tube(P, list(np.linspace(.050 if big else .032, .008, 10)), [np.array((.24, .33, .07))] * 10, seg=6, cap=False)
        if big: q = spline(P[:8], 2); info['branches'].append([unity(q[k]) + [round(float(np.interp(k / (len(q) - 1), (0, 1), (.052, .026))), 3)] for k in np.linspace(0, len(q) - 1, 8).astype(int)])
        for sg in (-1, 1):                                                                 # two drooping halves make a V-shaped frond
            V, N, C, U = [], [], [], []
            for k, p in enumerate(P):
                t = k / 9; wd = L * .235 * math.sin(math.pi * min(1, .10 + t * .92)) ** .55; tone = (lo * (1 - t) + hi * t) * (.9 + .2 * rs.rand())
                for o, (e, dz) in enumerate(((0, 0), (.55, .02), (1, -.16 - .25 * t))): V.append(p + sd * sg * wd * e + (0, 0, wd * dz)); N.append(unit(d * .25 + (0, 0, 1) + sd * sg * .35 * e)); C.append(tone * (1 + .12 * e)); U.append((.75 + sg * .245 * e, .006 + .488 * t))
            l.add(V, N, C, U, [f for k in range(9) for o in (0, 1) for f in ((3 * k + o, 3 * k + o + 1, 3 * k + o + 4, 3 * k + o + 3),)])
    a, b = w.obj('Wood', reach=.8, rays=20), l.obj('Leaves', ao=False); data[name] = info; export(f'{out}/{name}.fbx', [a, b]); made.append(name)
    if prev: pv(a, b, name, H + 1.5, (.35, -1, .10))
palm('Tree_Palm', 7.2, 1.5, 61); palm('Tree_PalmTall', 9.4, 2.4, 71)
def tuft(w, l):
    for i in range(46):
        a = i * 2.4; r = .19 * math.sqrt(i / 46); d = np.array((math.cos(a + .6), math.sin(a + .6), 0)); sd = np.array((-d[1], d[0], 0)); p = np.array((math.cos(a) * r, math.sin(a) * r, -.03)); h = .55 + .45 * l.rs.rand(); b = h * (.25 + .5 * l.rs.rand()); V, N, C = [], [], []
        for k in range(5): t = k / 4; q = p + d * b * t * t + np.array((0, 0, h * (t - .22 * t * t))); wd = .013 * (1 - t) ** .7 + .001; V += [q - sd * wd, q + sd * wd]; N += [unit((0, 0, 1) + d * .3)] * 2; C += [np.array((.14, .20, .07)) * (1 - t) + np.array((.62, .58, .26)) * t] * 2
        l.add(V, N, C, [(.75, .75)] * 10, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(4)])
plain('BeachGrass', tuft, 1)
def drift(w, l):
    G, G2 = np.array((.44, .38, .31)), np.array((.33, .27, .21)); T = spline([(-1.7, .05, .14), (-.7, -.10, .20), (.4, .06, .17), (1.5, -.08, .30), (2.0, .10, .58)], 5); w.tube(T, list(np.linspace(.17, .05, len(T))), [G if i % 3 else G2 for i in range(len(T))], seg=11, flute=.09, tip=(.50, .42, .32))
    for a, b, c, r in (((-.5, -.08, .22), (-.1, -.5, .55), (.05, -.62, .95), .075), ((.6, .03, .22), (.75, .45, .48), (1.1, .72, .55), .06), ((-1.5, .05, .16), (-1.95, .30, .32), (-2.2, .32, .60), .08), ((-1.55, .02, .14), (-1.9, -.28, .18), (-2.25, -.42, .12), .07)): w.tube(spline([a, b, c], 4), list(np.linspace(r, .018, 9)), G, seg=7, flute=.06, tip=(.50, .42, .32))
plain('Driftwood', drift, 1)
def shells(w, l):
    def scallop(p, r, yaw, c):
        Q = R(16, 0, yaw); V, N, C = [], [], []; n, m = 16, 4
        for i in range(m + 1):
            for j in range(n + 1): t = (j / n - .5) * 2.5; k = i / m; rr = r * k * (1 + .05 * math.cos(j * math.pi)); V.append(np.array(p) + Q @ np.array((math.sin(t) * rr, math.cos(t) * rr, r * .34 * math.sin(k * 2.2) + .012 * r * 6 * k * (j % 2) * .12))); N.append(unit(Q @ np.array((math.sin(t) * (k - .4) * .9 + .30 * (1 if j % 2 else -1), math.cos(t) * (k - .4) * .9, 1)))); C.append(np.array(c) * (1.05 if j % 2 else .72) * (.75 + .35 * k))
        w.add(V, N, C, [(0, 0)] * len(V), [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(m) for j in range(n)])
    def star(p, r, yaw, c):
        V, N, C = [np.array(p) + (0, 0, r * .24)], [(0, 0, 1)], [np.array(c) * 1.15]
        for j in range(20): t = math.radians(yaw) + j * math.pi / 10; k = (1, .74, .36, .74)[j % 4]; V.append(np.array(p) + (math.cos(t + (0, .10, 0, -.10)[j % 4]) * r * k, math.sin(t + (0, .10, 0, -.10)[j % 4]) * r * k, 0)); N.append(unit((math.cos(t), math.sin(t), .9))); C.append(np.array(c) * .8)
        w.add(V, N, C, [(0, 0)] * 21, [(0, 1 + j, 1 + (j + 1) % 20) for j in range(20)])
    scallop((0, 0, .01), .11, 20, (.92, .58, .46)); scallop((.34, .16, .01), .08, 150, (.93, .84, .70)); scallop((-.28, .26, .01), .07, -60, (.80, .52, .60)); star((-.16, -.30, .005), .17, 12, (.90, .34, .10)); star((.42, -.26, .005), .12, 50, (.78, .20, .28))
    for i in range(7): a = i * 2.4; w.blob((math.cos(a) * (.2 + .06 * i), math.sin(a) * (.2 + .06 * i), .012), (.045, .035, .022), (.42, .38, .34) if i % 2 else (.62, .56, .48), sub=0, seed=i)
plain('Shells', shells, .5)
json.dump(data, open(f'{out}/trees.json', 'w')); print('MADE', made)
