"""Ranger cabin, lookout tower, observatory, lighthouse, shed, telescopes, beach things and props. Set ONLY=Name,Name to rebuild some of them."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from wg_env import *
out = sys.argv[sys.argv.index('--') + 1]; prev = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else None
LOG, LOG2, END = (.27, .135, .060), (.33, .175, .080), (.50, .32, .16); PLANK, PLANK2, DARK = (.36, .205, .105), (.29, .155, .075), (.10, .055, .035)
ROOF, ROOF2 = (.085, .20, .165), (.12, .26, .20); STONE = (.33, .31, .29); IRON, BRASS, GLASS = (.045, .05, .06), (.62, .36, .085), (.55, .78, .85); RED, CREAM, CLOTH = (.62, .075, .055), (.80, .70, .52), (.20, .32, .42)
GLOW = (3.2, 1.7, .55)

ONLY = [n for n in os.environ.get('ONLY', '').split(',') if n]
def done(name, parts, h, tgt=None, d=(.7, -1, .35), ao=dict(), dist=2.4):
    if ONLY and name not in ONLY: return
    obs = [b.obj(n, **{**dict(rays=32, reach=1.5), **ao}) for n, b in parts]; export(f'{out}/{name}.fbx', obs)
    if prev:
        m = bpy.data.materials.new('v'); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; nt.links.new(at.outputs[0], mx.inputs[0]); nt.links.new(at.outputs[1], next(i for i in mx.inputs if i.name == 'Scale')); nt.links.new(mx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .75
        for o in obs: o.data.materials.append(m)
        shoot(f'{prev}_{name}', tgt or (0, 0, h * .45), h * dist, [d], size=(460, 420), lens=45, samples=20)

def log_wall(b, a, c, h, openings=(), r=.115, over=.28):
    """Stacked logs from a to c (xy). openings = (start, end, z0, z1) measured along the wall."""
    a, c = np.array((*a, 0.)), np.array((*c, 0.)); L = np.linalg.norm(c - a); d = (c - a) / L; n = int(h / (r * 1.86))
    for i in range(n):
        z = r + i * r * 1.86; cuts = sorted((s, e) for s, e, z0, z1 in openings if z0 - r * .5 < z < z1 + r * .3); x = -over; segs = []
        for s, e in cuts: segs.append((x, s)); x = e
        segs.append((x, L + over))
        for s, e in segs:
            if e - s < .05: continue
            k = max(2, int((e - s) / .8) + 1); b.tube([a + d * t + (0, 0, z) for t in np.linspace(s, e, k)], r * (.96 + .08 * b.rs.rand()), LOG if b.rs.rand() < .5 else LOG2, seg=9, tip=END, a=.14)
def frame(b, a, c, s, e, z0, z1, door=False, depth=.17):
    a, c = np.array((*a, 0.)), np.array((*c, 0.)); d = unit(c - a); ang = math.degrees(math.atan2(d[1], d[0])); Q = R(0, 0, ang); w = .055
    for t in (s, e): b.box(a + d * t + (0, 0, (z0 + z1) / 2), (w, depth, (z1 - z0) / 2 + w), PLANK, Q)
    b.box(a + d * (s + e) / 2 + (0, 0, z1 + w * .5), ((e - s) / 2 + w * 2.2, depth * 1.1, w), PLANK, Q)
    if not door:
        b.box(a + d * (s + e) / 2 + (0, 0, z0 - w * .5), ((e - s) / 2 + w * 2.2, depth * 1.35, w), PLANK, Q); b.box(a + d * (s + e) / 2 + (0, 0, (z0 + z1) / 2), (.022, .03, (z1 - z0) / 2), PLANK2, Q); b.box(a + d * (s + e) / 2 + (0, 0, (z0 + z1) / 2), ((e - s) / 2, .03, .022), PLANK2, Q)
def gable(b, x0, x1, y0, y1, z, rise, over=.55, c=(ROOF, ROOF2), n=9):
    """Shingled gable roof, ridge along X."""
    ym = (y0 + y1) / 2; half = (y1 - y0) / 2 + over; sl = math.atan2(rise, (y1 - y0) / 2); L = half / math.cos(sl)
    for sg in (-1, 1):
        for i in range(n):
            t = (i + .5) / n * L; zz = z + rise - math.sin(sl) * t + .06; yy = ym + sg * math.cos(sl) * t; Q = R(-sg * math.degrees(sl) - sg * 5, 0, 0); xs = np.linspace(x0 - over, x1 + over, 13)
            for k in range(12): b.box(((xs[k] + xs[k + 1]) / 2, yy, zz + .012 * b.rs.rand()), ((xs[k + 1] - xs[k]) / 2 - .008, L / n * .64, .026), c[(k * 7 + i * 3) % 5 == 0], Q, bev=.01, a=.18)
        for x in (x0 - over * .8, (x0 + x1) / 2, x1 + over * .8): P = [np.array((x, ym, z + rise - .02)), np.array((x, ym + sg * half * .98, z + rise - math.tan(sl) * half * .98 - .02))]; b.tube(P, .065, LOG, seg=7, tip=END)
    b.tube([(x0 - over, ym, z + rise + .10), (x1 + over, ym, z + rise + .10)], .085, LOG2, seg=8, tip=END)
def floor(b, x0, x1, y0, y1, z, along='x', c=PLANK, th=.05, w=.24):
    s0, s1 = (y0, y1) if along == 'x' else (x0, x1); n = int((s1 - s0) / w); ws = (s1 - s0) / n
    for i in range(n):
        m = s0 + ws * (i + .5); p, h = (((x0 + x1) / 2, m, z - th), ((x1 - x0) / 2, ws / 2 - .006, th)) if along == 'x' else ((m, (y0 + y1) / 2, z - th), (ws / 2 - .006, (y1 - y0) / 2, th)); b.box(p, h, c, bev=.008, a=.2)
def rail(b, p, q, h=1.0, posts=None):
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); n = posts or max(2, int(L / 1.1) + 1)
    for t in np.linspace(0, 1, n): x = p + (q - p) * t; b.tube([x, x + (0, 0, h)], .045, LOG2, seg=7, tip=END)
    for z in (h * .52, h * .97): b.tube([p + (0, 0, z), q + (0, 0, z)], .036, LOG, seg=7, tip=END)
def steps(b, p0, d, w, rise, run, n, c=PLANK):
    """n treads climbing along unit direction d from p0."""
    p0, d = np.array(p0, float), np.array(d, float); s = np.array((-d[1], d[0], 0)); Q = R(0, 0, math.degrees(math.atan2(d[1], d[0])))
    for i in range(n): b.box(p0 + d * run * (i + .5) + (0, 0, rise * (i + 1) - .04), (run * .56, w / 2, .04), c, Q, bev=.01, a=.16)
    for sg in (-1, 1): a, e = p0 + s * sg * w * .46 + (0, 0, -.06), p0 + d * run * n + s * sg * w * .46 + (0, 0, rise * n - .14); b.tube([a, e], .07, LOG, seg=7, tip=END)
def gablewall(b, x, y0, y1, z, rise):
    n = int(rise / .2)
    for i in range(n): f = 1 - (i + .5) / n; h = (y1 - y0) / 2 * f; ym = (y0 + y1) / 2; b.box((x, ym, z + (i + .5) * rise / n), (.05, h, rise / n / 2 - .004), PLANK2, bev=.008, a=.18)
def lantern(b, g, p):
    x, y, z = p; b.lathe([(0, -.17), (.075, -.17), (.075, -.14), (.06, -.135)], p, IRON, seg=8); b.lathe([(.06, .10), (.085, .10), (.03, .17), (0, .175)], p, IRON, seg=8); [b.tube([(x + math.cos(a) * .062, y + math.sin(a) * .062, z - .14), (x + math.cos(a) * .062, y + math.sin(a) * .062, z + .10)], .007, IRON, seg=4) for a in (.8, 2.4, 3.9, 5.5)]; g.lathe([(0, -.12), (.034, -.10), (.040, -.02), (.022, .06), (0, .08)], p, GLOW, seg=8, a=0)

# ================================================================= ranger cabin 7.4 x 5.6
reset(); b, gl = Build(3), Build(4); X, Y, H, F = 3.7, 2.8, 2.75, .32
b.box((0, 0, F / 2 - .28), (X + .1, Y + .1, F / 2 + .2), STONE, bev=.05)
w1, w2 = Build(11), Build(12); W = Build(13)
for a, c, op in (((-X, -Y), (X, -Y), [(2.95, 4.15, 0, 2.15), (.9, 2.1, .95, 1.95), (5.1, 6.5, .95, 1.95)]), ((-X, Y), (X, Y), [(1.6, 3.0, .95, 1.95), (4.7, 6.1, .95, 1.95)]), ((-X, -Y), (-X, Y), [(2.1, 3.5, .95, 1.95)]), ((X, -Y), (X, Y), [(2.1, 3.4, .0, 2.15)])):
    log_wall(W, a, c, H, op); [frame(W, a, c, s, e, z0, z1, door=z0 == 0) for s, e, z0, z1 in op]
W.V = [(x, y, z + F) for x, y, z in W.V]; b.add(W.V, W.N, W.C, W.U, W.F)
floor(b, -X, X, -Y, Y, F + .02); [gablewall(b, x, -Y - .1, Y + .1, F + H, 1.95) for x in (-X, X)]; gable(b, -X, X, -Y, Y, F + H, 2.05)
floor(b, -X, X, -Y - 1.9, -Y - .12, F, c=PLANK2); [b.tube([(x, -Y - 1.75, -.2), (x, -Y - 1.75, F + 2.45)], .085, LOG2, seg=8, tip=END) for x in (-X + .1, -1.15, 1.15, X - .1)]; b.tube([(-X - .3, -Y - 1.75, F + 2.45), (X + .3, -Y - 1.75, F + 2.45)], .085, LOG, seg=8, tip=END)
for i in range(6):                                                      # porch roof
    t = (i + .5) / 6; xs = np.linspace(-X - .4, X + .4, 14); [b.box(((xs[k] + xs[k + 1]) / 2, -Y - 2.05 * t, F + 3.02 - .50 * t), ((xs[k + 1] - xs[k]) / 2 - .008, .22, .024), (ROOF, ROOF2)[(k * 5 + i) % 4 == 0], R(14), bev=.01, a=.18) for k in range(13)]
rail(b, (-X + .1, -Y - 1.75, F), (-1.15, -Y - 1.75, F), .9); rail(b, (1.15, -Y - 1.75, F), (X - .1, -Y - 1.75, F), .9); steps(b, (0, -Y - 2.55, 0), (0, 1, 0), 1.9, F / 2, .33, 2)
b.box((-2.4, Y + .28, 1.9), (.55, .42, 2.3), STONE, bev=.05, a=.1); b.box((-2.4, Y + .28, 4.75), (.40, .32, .85), STONE, bev=.05); b.box((-2.4, Y + .28, 5.65), (.48, .40, .08), (.22, .21, .20), bev=.03)
for i in range(46): sx = b.rs.choice((-1, 1)); b.box((-2.4 + (b.rs.rand() - .5) * .95, Y + .70, .1 + 3.9 * b.rs.rand()), (.10 + .08 * b.rs.rand(), .035, .06 + .04 * b.rs.rand()), np.array(STONE) * (.75 + .6 * b.rs.rand()), bev=.02)
# furniture
b.box((1.9, 1.95, F + .80), (.95, .45, .035), PLANK); [b.box((1.9 + sx * .85, 1.95 + sy * .36, F + .39), (.045, .045, .39), PLANK2) for sx in (-1, 1) for sy in (-1, 1)]
b.box((-2.75, -1.35, F + .30), (.60, 1.05, .10), PLANK2); b.box((-2.75, -1.35, F + .46), (.56, 1.0, .09), CREAM, bev=.05); b.box((-2.75, -1.05, F + .53), (.585, .70, .05), RED, bev=.04); b.box((-2.75, -2.12, F + .60), (.40, .17, .07), (.85, .82, .75), bev=.05); b.box((-2.75, -2.42, F + .55), (.62, .05, .42), PLANK)
for z in (1.1, 1.55, 2.0): b.box((3.40, 1.7, F + z), (.17, .85, .022), PLANK)
for i in range(13): b.box((3.40, 1.0 + i * .10, F + 1.23 + .0), (.10, .032, .10 + .03 * b.rs.rand()), [RED, CLOTH, CREAM, ROOF2, BRASS][i % 5], bev=.006)
for i in range(4): b.lathe([(0, 0), (.06, 0), (.065, .14), (.045, .17), (0, .17)], (3.40, 1.1 + i * .3, F + 1.572), [CLOTH, CREAM, RED, BRASS][i], seg=10)
b.box((0, .2, F + .035), (1.35, .95, .008), RED, bev=.004); b.box((0, .2, F + .045), (1.12, .74, .006), CREAM, bev=.004); b.box((0, .2, F + .053), (.95, .58, .006), CLOTH, bev=.004)
lantern(b, gl, (-.95, -Y - .42, F + 2.05)); lantern(b, gl, (0, .2, F + 2.45)); b.tube([(0, .2, F + 2.6), (0, .2, F + 4.6)], .008, IRON, seg=4)
b.box((-2.4, Y - .30, F + .45), (.75, .28, .45), STONE, bev=.04); b.box((-2.4, Y - .60, F + .40), (.42, .05, .30), (.03, .025, .02), bev=.01); gl.box((-2.4, Y - .62, F + .22), (.26, .04, .07), GLOW, bev=.02, a=0)
done('Cabin', [('Solid', b), ('Glow', gl)], 5.6, d=(.75, -1, .32))

# ================================================================= lookout tower, deck at 6 m
reset(); b, gl = Build(5), Build(6); D = 6.0; q = 2.2
for sx in (-1, 1):
    for sy in (-1, 1): b.tube([(sx * 2.05, sy * 2.05, -.8), (sx * 1.85, sy * 1.85, D), (sx * 1.85, sy * 1.85, D + 2.55)], [.17, .14, .12], LOG2, seg=9, tip=END); b.box((sx * 2.03, sy * 2.03, -.1), (.30, .30, .32), STONE, bev=.05)
for s in range(4):
    Q = R(0, 0, 90 * s)
    for z0, z1 in ((.5, 3.0), (3.1, 5.6)):
        if s == 1 or s == 0:
            pass
        for sg in (-1, 1): b.tube([Q @ np.array((-1.98 * sg, -1.98, z0)), Q @ np.array((1.92 * sg, -1.93, z1))], .06, LOG, seg=6, tip=END)
    b.tube([Q @ np.array((-2.05, -1.95, 3.05)), Q @ np.array((2.05, -1.95, 3.05))], .075, LOG, seg=7, tip=END); b.tube([Q @ np.array((-2.5, -1.88, D - .22)), Q @ np.array((2.5, -1.88, D - .22))], .10, LOG, seg=8, tip=END)
floor(b, -q - .15, q + .15, -q - .15, q + .15, D, th=.05); g = q + .08
rail(b, (-g, -g, D), (g, -g, D), 1.0); rail(b, (-g, -g, D), (-g, g, D), 1.0); rail(b, (g, -g, D), (g, g, D), 1.0); rail(b, (-.6, g, D), (g, g, D), 1.0)
# stairs: up the +X side, landing, then along +Y to the deck
n = 12; rise = 3.0 / n; run = 3.35 / n; steps(b, (3.05, -2.2, 0), (0, 1, 0), 1.25, rise, run, n); floor(b, 2.35, 3.75, 1.15, 3.75, 3.0); [b.tube([(x, y, -.6), (x, y, 3.0)], .10, LOG2, seg=8) for x, y in ((3.65, 1.25), (3.65, 3.65), (2.45, 3.65))]
steps(b, (2.35, 3.05, 3.0), (-1, 0, 0), 1.25, rise, run, n); floor(b, -2.35, -1.0, 2.3, 3.70, D); [b.tube([(x, 3.6, -.6), (x, 3.6, D)], .10, LOG2, seg=8) for x in (-2.25, -1.1)]
rail(b, (3.70, 1.15, 3.0), (3.70, 3.70, 3.0)); rail(b, (3.70, 3.70, 3.0), (2.40, 3.70, 3.0)); rail(b, (-1.0, 3.66, D), (-2.30, 3.66, D)); rail(b, (-2.32, 3.66, D), (-2.32, 2.35, D))
def srail(p, q): p, q = np.array(p, float), np.array(q, float); [b.tube([p + (q - p) * t, p + (q - p) * t + (0, 0, .95)], .04, LOG2, seg=6, tip=END) for t in np.linspace(.05, .95, 5)]; b.tube([p + (0, 0, .93), q + (0, 0, .93)], .036, LOG, seg=6, tip=END)
srail((3.70, -2.2, .1), (3.70, 1.15, 3.0)); srail((2.35, 3.68, 3.1), (-1.0, 3.68, D)); srail((2.35, 2.42, 3.1), (-1.0, 2.42, D))
for s in range(4):                                                      # pyramid roof
    Q = R(0, 0, 90 * s); hw, zr, ap = 2.95, D + 2.45, 1.75; sl = math.atan2(ap, hw); L = hw / math.cos(sl)
    for i in range(8):
        t0 = (i + .5) / 8; y = -hw * t0; z = zr + ap * (1 - t0); wd = hw * (t0 + .06); k = max(1, int(wd * 2 / .5)); xs = np.linspace(-wd, wd, k + 1)
        for j in range(k): b.box(Q @ np.array(((xs[j] + xs[j + 1]) / 2, y, z + .012 * b.rs.rand())), ((xs[j + 1] - xs[j]) / 2 - .006, L / 8 * .64, .024), ((.40, .10, .055), (.50, .15, .07))[(i * 3 + j * 5) % 4 == 0], Q @ R(math.degrees(sl) + 5), bev=.01, a=.18)
    b.tube([Q @ np.array((-hw, -hw, zr + .02)), Q @ np.array((0, 0, zr + ap + .05))], .06, LOG2, seg=6); b.tube([Q @ np.array((-2.1, -1.85, zr + .02)), Q @ np.array((2.1, -1.85, zr + .02))], .085, LOG, seg=7, tip=END)
b.tube([(0, 0, zr + ap - .1), (0, 0, zr + ap + 1.5)], [.045, .02], IRON, seg=6); b.add([(0, .0, zr + ap + 1.45), (0, .75, zr + ap + 1.25), (0, 0, zr + ap + .98)] * 2, [(1, 0, 0)] * 3 + [(-1, 0, 0)] * 3, [RED] * 6, [(0, 0)] * 6, [(0, 2, 1), (3, 4, 5)])
lantern(b, gl, (0, 0, D + 2.15)); b.box((-1.75, -1.2, D + .45), (.32, .75, .03), PLANK); [b.box((-1.75, -1.2 + s * .6, D + .21), (.28, .04, .21), PLANK2) for s in (-1, 1)]
done('LookoutTower', [('Solid', b), ('Glow', gl)], 9.8, d=(1, .9, .28), dist=2.1)

# ================================================================= observatory (dome slit opens to -Y)
reset(); b, gl = Build(8), Build(9); r = 3.6; hw = 2.9; do = math.radians(20)
def ring(r0, r1, z0, z1, a0, a1, c, seg, bricks=False):
    for i in range(seg): t = (a0 + (a1 - a0) * (i + .5) / seg); w = (a1 - a0) / seg * (r0 + r1) / 4; b.box((math.cos(t) * (r0 + r1) / 2, math.sin(t) * (r0 + r1) / 2, (z0 + z1) / 2), (w * .985, (r1 - r0) / 2, (z1 - z0) / 2 - .004), c, R(0, 0, math.degrees(t) - 90), bev=.03, a=.16)
b.lathe([(r + .8, -.8), (r + .75, .18), (0, .18)], (0, 0, 0), STONE, seg=36); mid = math.pi / 2
for i in range(9):                                                      # stone courses, door faces +Y
    z = .18 + i * hw / 9; a0 = mid + do if z < 2.2 else mid - math.pi + (i % 2) * .08; a1 = mid - do + 2 * math.pi if z < 2.2 else mid + math.pi + (i % 2) * .08; ring(r - .32, r, z, z + hw / 9, a0, a1, STONE if i else (.24, .23, .22), 26)
for s in (-1, 1): a = mid + s * (do + .02); b.box((math.cos(a) * (r - .15), math.sin(a) * (r - .15), 1.25), (.09, .24, 1.10), PLANK, R(0, 0, math.degrees(a) - 90))
b.box((0, r - .10, 2.32), (1.45, .30, .12), PLANK); ring(r - .42, r + .14, hw + .18, hw + .42, 0, 2 * math.pi, (.40, .38, .36), 30)
DOME, RIB = (.13, .33, .36), (.62, .36, .085); half = math.radians(14); sl0 = -math.pi / 2; seg = 40; rows = 12
dome = lambda th, ph, rr: np.array((math.cos(th) * math.cos(ph) * rr, math.sin(th) * math.cos(ph) * rr, math.sin(ph) * rr * .96 + hw + .40))
for inner in (0, 1):
    rr = r - .02 - inner * .10; V, N, C, F = [], [], [], []
    for i in range(rows + 1):
        ph = math.pi / 2 * i / rows
        for j in range(seg + 1): lim = min(half / max(math.cos(ph), .12), 1.2) if i < rows - 1 else 1.2; th = sl0 + lim + (2 * math.pi - 2 * lim) * j / seg; p = dome(th, ph, rr); V.append(p); N.append(unit((p - (0, 0, hw + .4)) * (1 if not inner else -1))); C.append(np.array(DOME) * (1 + .12 * ((j // 5) % 2)) if not inner else np.array((.30, .20, .12)))
    for i in range(rows):
        for j in range(seg): k = i * (seg + 1) + j; f = (k, k + 1, k + seg + 2, k + seg + 1); F.append(f if not inner else f[::-1])
    b.add(V, N, C, [(0, 0)] * len(V), F)
for j in range(0, 9): th = sl0 + half + .02 + (2 * math.pi - 2 * half - .04) * j / 8; b.tube([dome(th if i < 9 else th, math.pi / 2 * i / 10, r + .01) for i in range(10)], .045, RIB, seg=5) if 0 < j < 8 else None
for s in (-1, 1): b.tube([dome(sl0 + s * min(half / max(math.cos(math.pi / 2 * i / 12), .12), 1.2), math.pi / 2 * i / 12, r) for i in range(11)], .075, RIB, seg=6)
b.lathe([(.30, .0), (.10, .10), (.16, .24), (0, .30)], (0, .35, hw + .40 + r * .955), RIB, seg=12)
b.lathe([(1.92, .2), (1.92, 1.58), (1.85, 1.64), (0, 1.64)], (0, -.9, 0), PLANK2, seg=30); floor(b, -1.25, 1.25, -2.15, .35, 1.665, th=.02); steps(b, (0, 2.62, .24), (0, -1, 0), 1.2, .235, .285, 6)
[b.tube([(math.cos(a) * 1.8, -.9 + math.sin(a) * 1.8, 1.6), (math.cos(a) * 1.8, -.9 + math.sin(a) * 1.8, 2.45)], .035, BRASS, seg=6) for a in np.radians([5, 40, 140, 175])]; [b.tube([(math.cos(a) * 1.8, -.9 + math.sin(a) * 1.8, 2.45) for a in np.radians(np.linspace(q, q + 35, 6))], .03, BRASS, seg=6) for q in (5, 140)]
floor(b, -2.3, 2.3, -2.3, 2.3, .235, th=.03); b.lathe([(3.22, .24), (0, .24)], (0, 0, 0), (.20, .13, .08), seg=36)
b.box((-2.35, .6, 1.02), (.32, .8, .035), PLANK); [b.box((-2.35, .6 + s * .7, .62), (.28, .04, .39), PLANK2) for s in (-1, 1)]; b.box((-2.35, .4, 1.07), (.22, .30, .006), CREAM, bev=.002); b.lathe([(0, 0), (.10, 0), (.03, .05), (.03, .16), (.13, .20), (.17, .32), (.13, .44), (0, .49)], (-2.35, 1.1, 1.055), CLOTH, seg=14)
for z in (.75, 1.25, 1.75): b.box((2.55, .7, z), (.17, .8, .02), PLANK, R(0, 0, 0)); [b.box((2.55, .05 + k * .11, z + .13), (.10, .034, .09 + .03 * b.rs.rand()), [RED, CLOTH, CREAM, ROOF2, BRASS][(k * 3 + int(z * 4)) % 5], bev=.006) for k in range(12 if z < 1.7 else 5)]
lantern(b, gl, (.95, r + .22, 2.0)); lantern(b, gl, (0, 2.4, 2.75)); steps(b, (0, r + 1.35, -.02), (0, -1, 0), 1.8, .10, .30, 2, c=STONE)
done('Observatory', [('Solid', b), ('Glow', gl)], 7, d=(.6, -1, .30), ao=dict(reach=1.3))

# ================================================================= shed
reset(); b = Build(10); X, Y, H = 1.7, 1.5, 2.3
for (cx, cy, L, ang) in ((-1.25, -Y, .45, 0), (1.25, -Y, .45, 0), (0, Y, X, 0), (-X, 0, Y, 90), (X, 0, Y, 90)):
    n = max(2, round(L * 2 / .21)); Q = R(0, 0, ang)
    for i in range(n): b.box(np.array((cx, cy, H / 2 + .1)) + Q @ np.array(((-L + (i + .5) * 2 * L / n), 0, 0)), (L / n - .006, .035, H / 2 + .02 * b.rs.rand()), PLANK if i % 3 else PLANK2, Q, bev=.008, a=.2)
b.box((0, -Y, 2.30), (.82, .035, .16), PLANK); [b.box((x, y, H / 2 + .05), (.06, .06, H / 2 + .08), LOG2) for x in (-X, X) for y in (-Y, Y)]; floor(b, -X, X, -Y, Y, .10); [gablewall(b, x, -Y, Y, H + .1, .95) for x in (-X, X)]; gable(b, -X, X, -Y, Y, H + .1, 1.0, over=.35, c=((.30, .17, .09), (.36, .22, .11)), n=6)
b.box((.95, 1.15, .85), (.62, .26, .03), PLANK); [b.box((.95 + s * .5, 1.15, .47), (.035, .22, .36), PLANK2) for s in (-1, 1)]
done('Shed', [('Solid', b)], 3.4)

# ================================================================= telescopes: Base stays, Tube pivots (origin = pivot)
def telescope(name, L, r, h, big):
    reset(); b, t = Build(15), Build(16)
    if big: b.lathe([(0, 0), (.55, 0), (.55, .10), (.40, .16), (.22, .30), (.17, h - .45), (.24, h - .35), (.24, h - .28), (0, h - .28)], (0, 0, 0), (.16, .17, .19), seg=20); b.lathe([(.56, .02), (.58, .05), (.56, .08)], (0, 0, 0), BRASS, seg=20)
    else: [b.tube([(math.cos(a) * .08, math.sin(a) * .08, h - .22), (math.cos(a) * .42, math.sin(a) * .42, 0)], [.030, .022], PLANK, seg=7) for a in (.5, 2.6, 4.7)]; b.lathe([(0, h - .28), (.10, h - .26), (.10, h - .18), (0, h - .16)], (0, 0, 0), BRASS, seg=14)
    for s in (-1, 1): b.box((s * (r + .045), 0, h - .10), (.022, .06 + r * .3, .20 + r * .2), BRASS, bev=.01)
    b.box((0, 0, h - .30 + (0 if big else .06)), (r + .067, .06, .03), BRASS, bev=.01); Q = R(90)                                   # lathe axis z -> -Y
    t.lathe([(0, -L * .42), (r * .42, -L * .42), (r * .42, -L * .36), (r * .30, -L * .34), (r * .30, -L * .24), (r * .55, -L * .22), (r * .62, -L * .12), (r * .62, L * .05)], (0, 0, 0), BRASS, seg=18, rot=Q); t.lathe([(r * .82, -L * .13), (r * .82, L * .30)], (0, 0, 0), (.12, .28, .32) if big else (.30, .11, .05), seg=20, rot=Q)
    t.lathe([(r * .60, -L * .13), (r * .90, -L * .13), (r * .90, -L * .09), (r * .82, -L * .09)], (0, 0, 0), BRASS, seg=20, rot=Q); t.lathe([(r * .82, L * .28), (r * 1.0, L * .28), (r * 1.0, L * .33), (r * .95, L * .34), (r * .95, L * .56), (r * 1.06, L * .57), (r * 1.06, L * .60), (r * .90, L * .60), (r * .88, L * .57)], (0, 0, 0), BRASS, seg=20, rot=Q); t.lathe([(r * .9, L * .565), (0, L * .575)], (0, 0, 0), (.10, .20, .28), seg=20, rot=Q)
    t.tube([(0, L * .25, r * 1.25), (0, -L * .05, r * 1.25)], r * .20, IRON, seg=10); [t.box((0, y, r * 1.0), (.012, .012, r * .22), BRASS) for y in (L * .16, .02)]; t.tube([(-r * 1.15, 0, 0), (r * 1.15, 0, 0)], r * .16, IRON, seg=8)
    done(name, [('Base', b), ('Tube', t)], h * 1.2, ao=dict(ground=False, reach=.5))
    # the preview shows Tube at the origin on purpose: Unity lifts it to the pivot height
telescope('Telescope_Field', 1.15, .085, 1.42, False); telescope('Telescope_Dome', 3.4, .27, 1.75, True)

# ================================================================= props
def prop(name, fn, h, glow=None, **k):
    if ONLY and name not in ONLY: return
    reset(); b = Build(31); g = Build(32); fn(b, g); done(name, [('Solid', b)] + ([('Glow', g)] if g.V else []), h, **k)
def ammo(b, g):
    b.box((0, 0, .11), (.20, .13, .11), (.10, .19, .08), bev=.015); b.box((0, 0, .225), (.212, .142, .022), (.13, .24, .10), bev=.01); b.box((0, -.135, .12), (.10, .004, .05), (.90, .62, .12), bev=.002); b.box((0, -.148, .20), (.028, .010, .035), BRASS, bev=.004); b.tube(spline([(-.09, 0, .245), (-.06, 0, .30), (.06, 0, .30), (.09, 0, .245)], 4), .012, IRON, seg=6); [b.tube([(x, -.141, .095), (x, -.141, .135), (x, -.141, .155)], [.012, .012, .003], BRASS, seg=8) for x in (-.05, 0, .05)]
prop('AmmoBox', ammo, .4)
def crate(b, g):
    for z in (.1, .3, .5, .7): [b.box(np.array((0, 0, z)) + R(0, 0, a) @ np.array((0, -.38, 0)), (.38, .022, .092), PLANK, R(0, 0, a), bev=.01, a=.2) for a in (0, 90, 180, 270)]
    [b.box((x, y, .40), (.05, .05, .405), PLANK2) for x in (-.38, .38) for y in (-.38, .38)]; [b.box((0, y, .80), (.40, .092, .022), PLANK, a=.2) for y in (-.3, -.1, .1, .3)]
prop('Crate', crate, 1)
def barrel(b, g):
    for i in range(16): a = i * math.pi / 8; d = np.array((math.cos(a), math.sin(a), 0)); b.tube([d * r + (0, 0, z) for r, z in ((.27, 0), (.33, .22), (.35, .45), (.33, .68), (.27, .90))], .068, PLANK if i % 2 else PLANK2, seg=6, a=.12)
    [b.lathe([(r, z - .03), (r + .012, z - .03), (r + .012, z + .03), (r, z + .03)], (0, 0, 0), IRON, seg=20) for r, z in ((.385, .20), (.385, .70))]; b.lathe([(.29, .87), (0, .87)], (0, 0, 0), PLANK, seg=16)
prop('Barrel', barrel, 1)
def fire(b, g):
    for i in range(11): a = i * 2 * math.pi / 11; b.blob((math.cos(a) * .55, math.sin(a) * .55, .07), (.15, .13, .11), STONE, sub=1, seed=i)
    [b.tube([(math.cos(a) * .42, math.sin(a) * .42, .06), (-math.cos(a) * .06, -math.sin(a) * .06, .42)], [.065, .05], LOG, seg=7, tip=END) for a in (0, 1.25, 2.5, 3.8, 5.0)]
    for i in range(7): a = i * 2.4; q = .035 * i; h = .55 - .05 * i; g.lathe([(0, .08), (.075, .16), (.055, .08 + h * .55), (0, .08 + h)], (math.cos(a) * q, math.sin(a) * q, 0), (3.6, 1.5 + .12 * i, .28), seg=7, a=.1)
prop('Campfire', fire, 1)
def tent(b, g):
    n = 9; Hh, W_, L = 1.75, 1.35, 1.5; prof = [(-W_ * (1 - t) - .10 * math.sin(t * math.pi), Hh * t) for t in np.linspace(0, 1, n)]; prof += [(-x, z) for x, z in prof[-2::-1]]
    for inner in (0, 1):
        V, N, C, F = [], [], [], []; m = len(prof)
        for iy, y in enumerate(np.linspace(-L, L, 7)):
            for k, (x, z) in enumerate(prof): sag = -.05 * math.sin((iy / 6) * math.pi) * (z / Hh); nx = unit((np.sign(x) * Hh if x else 0, 0, W_)); s = -1 if inner else 1; V.append(np.array((x, y, z + sag)) - nx * .02 * inner); N.append(nx * s); C.append(np.array((.72, .30, .07) if (iy // 1) % 2 else (.80, .66, .42)) * (.6 if inner else 1))
        for iy in range(6):
            for k in range(m - 1): q = iy * m + k; f = (q, q + m, q + m + 1, q + 1); F.append(f[::-1] if inner else f)
        b.add(V, N, C, [(0, 0)] * len(V), F)
    for y in (-L, L): b.tube([(0, y, 0), (0, y, Hh + .14)], .035, LOG2, seg=7, tip=END)
    bk = [(x, L - .02, z) for x, z in prof]; b.add(bk + bk, [(0, 1, 0)] * len(bk) + [(0, -1, 0)] * len(bk), [(.80, .66, .42)] * len(bk) + [(.5, .4, .26)] * len(bk), [(0, 0)] * 2 * len(bk), [tuple(range(len(bk))), tuple(range(2 * len(bk) - 1, len(bk) - 1, -1))])
    b.box((-.45, .15, .07), (.36, .95, .07), CLOTH, bev=.05); b.box((-.45, .85, .17), (.28, .16, .06), CREAM, bev=.05); [b.tube([(s * W_ * .6, y, Hh * .4), (s * (W_ + .75), y * 1.25, 0)], .008, CREAM, seg=4) for s in (-1, 1) for y in (-L, L)]
prop('Tent', tent, 2)
def fence(b, g): [b.tube([(x, 0, -.3), (x, 0, 1.05)], .07, LOG2, seg=8, tip=END) for x in (-1.5, 0, 1.5)]; [b.tube([(-1.62, .0, z), (0, .05 * (-1) ** i, z + .03), (1.62, 0, z)], .05, LOG, seg=7, tip=END) for i, z in enumerate((.42, .85))]
prop('Fence', fence, 1.5)
def sign(b, g):
    b.tube([(0, 0, -.3), (0, 0, 2.1)], .075, LOG2, seg=8, tip=END)
    for z, a, c in ((1.80, 8, PLANK), (1.45, 170, CREAM), (1.10, 65, PLANK)): Q = R(0, 0, a); b.box(Q @ np.array((.30, -.09, 0)) + (0, 0, z), (.48, .022, .115), c, Q); b.box(Q @ np.array((.80, -.09, 0)) + (0, 0, z), (.082, .022, .082), c, Q @ R(0, 45, 0)); [b.box(Q @ np.array((.05 + k * .13, -.114, 0)) + (0, 0, z), (.045, .003, .022), DARK, Q, bev=.001) for k in range(5)]
prop('Signpost', sign, 2.2)
def rack(b, g): b.box((0, .04, .55), (.75, .025, .55), PLANK2); [b.box((0, -.02, z), (.75, .05, .04), PLANK) for z in (.18, .85)]; [b.box((x, -.09, z), (.022, .055, .022), BRASS) for x in (-.45, -.15, .15, .45) for z in (.22, .89)]
prop('WeaponRack', rack, 1.2, ao=dict(ground=False))
def lamp(b, g): b.tube([(0, 0, -.3), (0, 0, 2.2)], [.08, .06], LOG2, seg=8, tip=END); b.tube([(0, 0, 2.0), (.45, 0, 2.12)], .035, LOG, seg=6, tip=END); lantern(b, g, (.40, 0, 1.88))
prop('LanternPost', lamp, 2.3)
def bench(b, g): b.tube([(-.9, 0, .32), (.9, 0, .34)], .20, LOG2, seg=12, tip=END); [b.tube([(x, -.22, .06), (x, .22, .06)], .085, LOG, seg=8, tip=END) for x in (-.55, .55)]
prop('LogBench', bench, 1)
# ================================================================= lighthouse, door and balcony face -Y
WHITE, BAND, TRIM = (.80, .77, .70), (.62, .070, .045), (.060, .085, .100)
def wedge(b, a0, a1, r0, r1, z0, z1, c, n=3, a=.12):
    """Slice of a ring with flat faces."""
    c = b.vary(c, a); P = lambda r, t, z: np.array((math.cos(t) * r, math.sin(t) * r, z)); T = np.linspace(a0, a1, n + 1)
    def quad(p, nn): b.add(p, [nn] * 4, [c] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
    for t, u in zip(T, T[1:]):
        m = (t + u) / 2; d = np.array((math.cos(m), math.sin(m), 0)); quad([P(r0, t, z1), P(r1, t, z1), P(r1, u, z1), P(r0, u, z1)], (0, 0, 1)); quad([P(r0, t, z0), P(r1, t, z0), P(r1, u, z0), P(r0, u, z0)], (0, 0, -1)); quad([P(r1, t, z0), P(r1, u, z0), P(r1, u, z1), P(r1, t, z1)], d); quad([P(r0, t, z0), P(r0, u, z0), P(r0, u, z1), P(r0, t, z1)], -d)
    for t, sg in ((a0, -1), (a1, 1)): quad([P(r0, t, z0), P(r1, t, z0), P(r1, t, z1), P(r0, t, z1)], (-math.sin(t) * sg, math.cos(t) * sg, 0))
def lighthouse():
    """Gallery at 18.2 m, 27 m to the tip. Three rooms on the way up, a balcony, a lamp room round a giant lens and the keeper's hut on the terrace. The door faces -Y, the sea lies at +Y."""
    reset(); b, g, gl = Build(41), Build(42), Build(43); F0, L1, L2, D, S, th = .2, 6.2, 12.2, 18.2, 64, .38; TEAL, BLOCK, IN, WOOD = (.10, .30, .33), (.40, .375, .345), (.62, .54, .42), (.31, .19, .105); GREY = (.40, .38, .35)
    rad = lambda z: 4.90 - 1.75 * (min(max(z, 0), D) / D) ** .8 + .42 * math.exp(-max(z, 0) / .9); A = lambda j: -math.pi / 2 + j * 2 * math.pi / S; pol = lambda r, deg, z=0.: np.array((math.cos(math.radians(deg)) * r, math.sin(math.radians(deg)) * r, z)); up = np.array((0, 0, 1.)); turn = lambda deg: R(0, 0, deg + 90)      # turn: x along the wall, -y outwards
    # ---- wall: rows of half a metre, with real openings
    zs = [F0 + .5 * i for i in range(36)] + [D - .06]; row = lambda z: int(round((z - F0) / .5)); F1, F2, F3 = (-65, 142), (127, 162), (-21, 209); e1, e2, e3 = 77, 289, 188
    WIN = [(150, 1.7), (30, 2.7), (-128, 3.7), (100, 4.7), (-40, 7.7), (-90, 7.7), (-8, 7.7), (165, 8.7), (215, 9.7), (260, 10.7), (300, 13.7), (20, 14.2), (90, 15.2), (150, 16.2), (250, 13.7), (200, 13.7), (-90, 16.2)]; side = [(round((a + 90) % 360 / 360 * S), row(z)) for a, z in WIN]; BD = round((-46 + 90) / 360 * S)
    def hole(i, j): j %= S; return i < 5 and j in (62, 63, 0, 1) or any(i in (r, r + 1) and (j - c) % S in (S - 1, 0) for c, r in side) or row(L2) <= i < row(L2) + 4 and (j - BD) % S in (S - 1, 0, 1)
    P = lambda i, j, k: np.array((math.cos(A(j)) * (rad(zs[i]) - th * k), math.sin(A(j)) * (rad(zs[i]) - th * k), zs[i])); Nn = lambda j, k: np.array((math.cos(A(j)), math.sin(A(j)), .08)) * (1 - 2 * k)
    def paint(i, j, k, z=None):                                                 # colour of row i at any point: weather runs over the rows without steps
        z = (zs[i] + zs[i + 1]) / 2 if z is None else z
        if k: f = z - max(l for l in (F0, L1, L2) if l <= z); return np.array(WOOD if f < 1. else IN) * (1 + (.10 if f < 1. else .035) * math.sin(j * (1.7 if f < 1. else .5) + (0 if f < 1. else z * 1.3)))
        c = np.array(BAND if 10 <= i < 16 or 22 <= i < 28 else WHITE) * (1 + .035 * math.sin(j * .59 + z * .8) + .025 * math.sin(j * 1.37 - z * 1.9)); st = max(0, math.sin(j * 2.63) * math.sin(j * .71 + 1)) ** 2; drip = st * (max(0, 1 - (D - .5 - z) / 5) + .7 * max(0, 1 - abs(L2 - z - 1.4) / 1.8) * (abs((j - BD + 32) % S - 32) < 8)); moss = max(0, 1 - (z - 1.5) / 4) * max(0, math.sin(A(j) - .3)) ** .5 * .5; return (c * (1 - .42 * drip) + np.array((.10, .045, .015)) * drip * .45) * (1 - moss) + np.array((.13, .17, .07)) * moss
    for i in range(len(zs) - 1):
        for j in range(S):
            if hole(i, j): continue
            for k in (0, 1): b.add([P(i, j, k), P(i, j + 1, k), P(i + 1, j + 1, k), P(i + 1, j, k)], [Nn(j, k), Nn(j + 1, k), Nn(j + 1, k), Nn(j, k)], [paint(i, j, k, zs[i] + .02), paint(i, j + 1, k, zs[i] + .02), paint(i, j + 1, k, zs[i + 1] - .02), paint(i, j, k, zs[i + 1] - .02)], [(0, 0)] * 4, [(0, 1, 2, 3)])
            for o, e in ((-1, j), (1, j + 1)):
                if hole(i, j + o): t = np.array((-math.sin(A(e)), math.cos(A(e)), 0)) * o; b.add([P(i, e, 0), P(i, e, 1), P(i + 1, e, 1), P(i + 1, e, 0)], [t] * 4, [WHITE] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
            for o, e in ((-1, i), (1, i + 1)):
                if 0 <= i + o < len(zs) - 1 and hole(i + o, j): b.add([P(e, j, 0), P(e, j + 1, 0), P(e, j + 1, 1), P(e, j, 1)], [(0, 0, o)] * 4, [WHITE] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
    for i in range(4):                                                          # hewn blocks round the foot
        z = .02 + i * .46; n = 40
        for k in range(n):
            a = (k + .5 * (i % 2)) * 360 / n; w = math.pi * 2 * rad(z + .2) / n / 2
            if i < 4 and abs((a + 90 + 180) % 360 - 180) < 14.5: continue
            b.box(pol(rad(z + .23) + .02 + .02 * b.rs.rand(), a, z + .23), (w - .014, .10, .212), np.array(BLOCK) * (.9 + .2 * b.rs.rand()), turn(a) @ R(-7 + i * 1.6), bev=.035, a=.10)
    for q in range(230):                                                        # single bricks that show through the paint
        a, i = b.rs.rand() * 360, b.rs.randint(4, 35); j = (a + 90) / 360 * S; z = zs[i] + .12 + .25 * b.rs.rand()
        if any(hole(i + d, int(j) + e) for d in (-1, 0, 1) for e in (-1, 0, 1)): continue
        b.box(pol(rad(z) - .015, a, z), (.13, .030, .055), paint(i, int(j) % S, 0) * (.86 + .2 * b.rs.rand()), turn(a), bev=.012, a=.05)
    for z, c, o, h in ((1.92, BLOCK, .13, .07), (5.2, TRIM, .06, .06), (8.2, TRIM, .06, .06), (L2 - 1.0, TRIM, .06, .06), (14.2, TRIM, .06, .06), (D - 1.75, WHITE, .10, .05), (D - 1.55, WHITE, .16, .05)): b.lathe([(rad(z) - .03, z - h), (rad(z) + o * .7, z - h), (rad(z) + o, z - h * .4), (rad(z) + o, z + h * .5), (rad(z) + o * .5, z + h), (rad(z) - .03, z + h)], (0, 0, 0), c, seg=60, arc=(math.radians(-90 + 14.8), math.radians(270 - 14.8)) if z < 3 else (0, 2 * math.pi))
    # ---- terrace: paving in rings on a stone drum, a parapet towards the sea, steps in front
    TR = 7.7; b.lathe([(TR + .75, -3.4), (TR + .45, -1.2), (TR + .16, -.10), (TR + .12, .02), (0, .02)], (0, 0, 0), STONE, seg=56); b.lathe([(rad(.2) + .02, .02), (rad(.2) - .02, F0 - .03), (0, F0 - .03)], (0, 0, 0), DARK, seg=56); rr = rad(F0) - .10; [b.box((-rr + 2 * rr * (i + .5) / 30, 0, F0 - .05), (rr / 30 - .006, math.sqrt(max(rr ** 2 - max(abs(-rr + 2 * rr * i / 30), abs(-rr + 2 * rr * (i + 1) / 30)) ** 2, .01)), .05), PLANK2 if i % 3 else PLANK, bev=.008, a=.18) for i in range(30)]
    for r0, r1, n in ((5.15, 6.0, 34), (6.0, 6.85, 40), (6.85, TR + .16, 46)):
        for k in range(n): a = (k + (r0 > 5.5) * .5) * 2 * math.pi / n; w = math.pi / n; wedge(b, a - w + .014 / r0, a + w - .014 / r0, r0 + .012, r1 - .012, -.02, .085 + .018 * b.rs.rand(), np.array(GREY) * (.88 + .24 * b.rs.rand()), 2, a=.08)
    for k in range(27):
        a = 18 + k * 5.4; b.box(pol(TR - .08, a, .38), (.35, .17, .30), np.array(BLOCK) * (.88 + .22 * b.rs.rand()), turn(a), bev=.05, a=.08)
        if k % 2 == 0: b.box(pol(TR - .08, a + 2.7, .74), (.66, .22, .06), GREY, turn(a + 2.7), bev=.03, a=.08)
    for q in range(34): a, r = b.rs.rand() * 300 - 40, TR + .55 + b.rs.rand() * 1.0; s = .22 + .34 * b.rs.rand(); b.blob(pol(r, a, -.55 + .2 * b.rs.rand()), (s * 1.2, s, s), STONE, sub=2, amp=.22, seed=q) if not -112 < a < -68 else None
    steps(b, (0, -TR - 1.10, -.16), (0, 1, 0), 2.6, .085, .40, 3, c=GREY)
    # ---- front door: stone surround, porch roof on brackets, two leaves standing open
    yd = rad(1.3); dz = F0 + 2.5
    for s in (-1, 1):
        for i in range(6): b.box((s * (1.17 + .05 * (i % 2)), -yd - .02 + .06, F0 + .21 + i * .42), (.17 + .05 * (i % 2), .30, .20), np.array(BLOCK) * (.92 + .16 * b.rs.rand()), bev=.035)
        b.tube([(s * 1.22, -yd - .10, 2.15), (s * 1.22, -yd - .48, 2.50), (s * 1.22, -yd - 1.02, 2.86)], .05, TRIM, seg=7); b.tube([(s * 1.22, -yd - .10, 2.86), (s * 1.22, -yd - 1.12, 2.90)], .05, TRIM, seg=7)
        Q = R(0, 0, s * 106); hx = np.array((s * .98, -yd - .10, 0)); leaf = lambda x, z: hx + Q @ np.array((-s * x, 0, 0)) + up * z; b.box(leaf(.47, F0 + 1.21), (.465, .034, 1.19), TEAL, Q, a=.05); [b.box(leaf(.47, F0 + z) + Q @ np.array((0, y, 0)), (.33, .012, h), np.array(TEAL) * .72, Q, bev=.01, a=.04) for z, h in ((.55, .36), (1.38, .36), (2.06, .20)) for y in (-.036, .036)]; [b.box(leaf(.16, F0 + z), (.18, .044, .030), IRON, Q, bev=.01) for z in (.30, 1.0, 1.85)]; b.lathe([(.020, -.075), (.040, -.070), (.040, -.050), (.018, -.045), (.018, .045), (.040, .050), (.040, .070), (.020, .075)], leaf(.86, F0 + 1.08), BRASS, seg=12, rot=Q @ R(90))
    b.box((0, -yd + .02, dz + .13), (1.42, .36, .15), BLOCK, bev=.04); b.box((0, -yd - .06, dz + .16), (.17, .34, .20), GREY, bev=.04)
    for i in range(5): f = (i + .5) / 5; [b.box((-1.5 + 3. * (k + .5) / 10, -yd - .02 - 1.2 * f, dz + .62 - .34 * f), (.146, .145, .022), BAND if (k + i) % 4 else np.array(BAND) * .8, R(16), bev=.01, a=.14) for k in range(10)]
    b.box((0, -yd - .30, dz + .28), (1.36, .04, .16), WHITE); [b.box((x, -yd - .355, dz + .28), (.045, .02, .10), TEAL) for x in np.linspace(-1.1, 1.1, 9)]; b.tube([(0, -yd - .2, dz + .42), (0, -yd - .62, dz + .32)], .02, IRON, seg=6); lantern(b, g, (0, -yd - .62, dz + .13)); b.box((0, -yd - .75, .13), (.62, .36, .025), CLOTH, bev=.012)
    # ---- windows: bars, sill, hood; shutters on the big ones
    for n, (a, z) in enumerate(WIN):
        c = round((a + 90) % 360 / 360 * S); a = c * 360 / S - 90; Q = turn(a); r = rad(z + .5); w = r * math.pi * 2 / S; m = pol(r - .20, a, z + .5); b.box(m, (.022, .03, .50), WHITE, Q); [b.box(m + up * h, (w, .03, .020), WHITE, Q) for h in (-.17, .17)]; [b.box(m + Q @ np.array((s * (w - .02), 0, 0)), (.045, .06, .52), WHITE, Q) for s in (-1, 1)]; gl.box(m, (w, .006, .50), (.75, .85, .85), Q, a=0)
        b.box(pol(r + .04, a, z - .06), (w + .16, .17, .055), GREY, Q @ R(-6), bev=.025); b.box(pol(r + .02, a, z + 1.07), (w + .14, .13, .075), GREY, Q, bev=.03); b.box(pol(r + .05, a, z + 1.11), (.085, .13, .115), BLOCK, Q, bev=.03)
        if n % 3 != 2:
            for s in (-1, 1): q = pol(r, a, z + .5) + Q @ np.array((s * (w + .29), -.05 + .06, 0)); T = Q @ R(0, 0, -s * 9); b.box(q, (.24, .024, .50), TEAL, T, a=.05); [b.box(q + T @ np.array((0, -.028, h)), (.20, .010, .032), np.array(TEAL) * .75, T @ R(24), bev=.006, a=.03) for h in np.linspace(-.38, .38, 8)]; b.box(q + T @ np.array((-s * .18, -.03, .28)), (.09, .012, .018), IRON, T); b.box(q + T @ np.array((-s * .18, -.03, -.28)), (.09, .012, .018), IRON, T)
    # ---- stairs along the wall, three flights of 29 treads, each floor open above the last of them
    W = 1.35; wall = lambda z: rad(z) - th; rise = 6. / 29
    def flight(z0, a0, span):
        da = span / 29; hr = []
        for i in range(29):
            z, a = z0 + rise * (i + 1), a0 + da * i; r1 = wall(z); r0 = wall(min(z0 + 6, D)) - W if z0 + 6 < D else 1.42; r0 = max(r0, r1 - W - .12); wedge(b, math.radians(a) - .02, math.radians(a + da) + .035, r0, r1 + .05, z - .075, z, PLANK if i % 2 else PLANK2, 2); wedge(b, math.radians(a), math.radians(a) + .012, r0 + .03, r1 + .05, z - rise - .01, z - .07, WOOD, 1); hr.append((a + da / 2, r0, z))
        b.tube([pol(r + .03, a, z - .16) for a, r, z in hr], .055, LOG2, seg=6); b.tube([pol(r + .05, a, z + .94) for a, r, z in hr], .034, BRASS, seg=8); b.tube([pol(r + .05, a, z + .50) for a, r, z in hr], .014, IRON, seg=5)
        for i, (a, r, z) in enumerate(hr): b.tube([pol(r + .05, a, z - .02), pol(r + .05, a, z + .94)], .026 if i in (0, 28) else .012, BRASS if i in (0, 28) else IRON, seg=6 if i in (0, 28) else 5)
        b.tube([pol(wall(z + .9) - .09, a, z + .92) for a, r, z in hr[::2] + hr[-1:]], .028, LOG, seg=6); q = hr[0]; b.lathe([(.05, 0), (.05, .95), (.07, .97), (.075, 1.03), (.05, 1.09), (0, 1.11)], pol(q[1] + .05, q[0] - 1, q[2] - rise), BRASS, seg=12)
        for i in (5, 14, 23): a, _, z = hr[i]; r1 = wall(z + 2.1); b.tube([pol(r1 + .02, a, z + 2.22), pol(r1 - .24, a, z + 2.26)], .016, IRON, seg=5); lantern(b, g, tuple(pol(r1 - .24, a, z + 2.07)))
    flight(F0, *F1); flight(L1, *F2); flight(L2, *F3)
    def storey(z, end, da, rin):
        op = end - 11.6 * da; r1 = wall(z) + .06; n = 22; ww = 2 * rin / n                                          # boards in the middle, a ring of boards round them
        for i in range(n): x = -rin + ww * (i + .5); h = math.sqrt(max(rin ** 2 - x * x, .02)); b.box((x, 0, z - .045), (ww / 2 - .005, h, .045), PLANK, bev=.006, a=.22)
        a0, a1 = end, op + 360; k = int((a1 - a0) / 7); [wedge(b, math.radians(a0 + (a1 - a0) * i / k) + .002, math.radians(a0 + (a1 - a0) * (i + 1) / k) - .002, rin - .04, r1, z - .09, z, PLANK2 if i % 2 else PLANK, 2, a=.16) for i in range(k)]
        for a in range(0, 360, 30): b.tube([pol(.0, a, z - .17), pol(rin if op < a < end or op < a - 360 < end or op < a + 360 < end else r1, a, z - .17)], .075, LOG2, seg=6)
        b.lathe([(rin - .03, z - .22), (rin + .03, z - .22), (rin + .03, z - .10), (rin - .03, z - .10)], (0, 0, 0), LOG, seg=40); pts = [pol(rin + .02, a, z) for a in np.linspace(op, end - 1.5 * da, 9)]; [b.tube([p, p + up * .96], .022, IRON, seg=6) for p in pts]; [b.tube([p + up * h for p in pts], r, c, seg=6) for h, r, c in ((.96, .034, BRASS), (.50, .014, IRON))]; q = pol(rin, op, z); b.tube([q + up * .96, pol(r1 - .1, op, z + .96)], .034, BRASS, seg=6); b.tube([q + up * .5, pol(r1 - .1, op, z + .5)], .014, IRON, seg=5); b.tube([pol((rin + r1) / 2, op, z), pol((rin + r1) / 2, op, z + .96)], .022, IRON, seg=6)
    storey(L1, e1, F1[1] / 29, wall(L1) - W); storey(L2, e2, F2[1] / 29, wall(L2) - W)
    # ---- ground floor: stores. first floor: the keeper's room. second floor: the watch room
    def put(o, deg, parts, z=0.):
        Q = turn(deg); [b.box(np.array(o) + Q @ np.array(c) + up * z, h, col, Q @ (r if r is not None else np.eye(3)), bev=.012, a=.10) for c, h, col, r in parts]
    b.lathe([(.62, F0), (.66, F0 + .05), (.66, F0 + 1.55), (.62, F0 + 1.62), (.36, F0 + 1.82), (.12, F0 + 1.88), (.12, F0 + 2.05), (0, F0 + 2.06)], (0, .2, 0), (.42, .24, .09), seg=30); [b.lathe([(.655, z - .03), (.685, z - .02), (.685, z + .02), (.655, z + .03)], (0, .2, 0), BRASS, seg=30) for z in (F0 + .3, F0 + .85, F0 + 1.4)]; b.tube([(0, .2, F0 + 2.0), (0, .2, L1 - .1)], .06, BRASS, seg=10); b.tube(spline([(.1, -.44, F0 + .35), (.1, -.62, F0 + .36), (.1, -.70, F0 + .30)], 4), .028, BRASS, seg=8); b.lathe([(.02, 0), (.10, .01), (.10, .03), (.02, .04)], (.1, -.60, F0 + .40), BAND, seg=14)      # the oil tank that feeds the lamp
    put(pol(3.85, 205), 205, [((0, 0, .84), (.95, .34, .035), PLANK, None)] + [((sx * .86, sy * .26, .41), (.045, .045, .41), PLANK2, None) for sx in (-1, 1) for sy in (-1, 1)] + [((0, 0, .30), (.88, .28, .02), PLANK2, None), ((-.55, .02, .92), (.16, .11, .05), IRON, None), ((-.55, .02, 1.02), (.20, .05, .06), IRON, None), ((.30, .05, .90), (.22, .14, .025), BAND, R(0, 0, 14)), ((.62, -.06, .93), (.07, .07, .06), TEAL, None)], F0)
    for i, (a, z) in enumerate(((226, 1.15), (226, 1.75))): put(pol(wall(z) - .16, a), a, [((0, 0, z), (.62, .15, .025), PLANK, None)] + [((x, 0, z + .12 + .03 * (k % 2)), (.05 + .02 * (k % 3), .08, .10 + .03 * (k % 2)), (TEAL, BAND, BRASS, CREAM, IRON)[(k + i) % 5], None) for k, x in enumerate(np.linspace(-.48, .48, 6))])
    [b.tube([pol(3.7, 100) + np.array((math.cos(t) * .34, math.sin(t) * .34, F0 + .05 + k * .075)) for t in np.linspace(0, 2 * math.pi, 19)], .042, (.52, .42, .26), seg=7, cap=False) for k in range(5)]
    for k in range(3): c = pol(wall(1.6) - .10, 108 + k * 11, 1.55); Q = turn(108 + k * 11); [b.tube([c + Q @ (np.array((math.cos(t), 0, math.sin(t))) * .30) for t in np.linspace(q * math.pi / 4, (q + 1) * math.pi / 4, 4)], .062, BAND if q % 2 else WHITE, seg=8, a=.02) for q in range(8)]
    Q = turn(-42); o = pol(3.0, -42, L1); put(o, -42, [((0, 0, .26), (1.02, .46, .06), PLANK, None), ((0, 0, .40), (.98, .43, .09), CREAM, None), ((.10, 0, .47), (.86, .455, .06), (.16, .26, .36), None), ((-.74, 0, .55), (.20, .32, .06), WHITE, R(0, -10)), ((-1.02, 0, .52), (.04, .48, .52), PLANK2, None), ((1.02, 0, .36), (.04, .48, .36), PLANK2, None)])                                                                  # bed under the window
    for k in range(4): b.box(o + Q @ np.array((-.45 + .4 * k, 0, .533)), (.09, .458, .004), BAND if k % 2 else CREAM, Q, bev=.002, a=.03)
    b.lathe([(1.35, L1), (1.35, L1 + .012), (0, L1 + .012)], (0, 0, 0), (.36, .07, .05), seg=40); b.lathe([(1.12, L1 + .012), (1.12, L1 + .016), (0, L1 + .016)], (0, 0, 0), CREAM, seg=40); b.lathe([(1.02, L1 + .016), (1.02, L1 + .020), (0, L1 + .020)], (0, 0, 0), (.10, .24, .28), seg=40)
    st = pol(1.75, 212, L1); b.lathe([(.30, .12), (.33, .16), (.33, .75), (.36, .78), (.36, .82), (.10, .84), (.09, .90)], st, IRON, seg=22); [b.tube([st + pol(.22, a), st + pol(.22, a, .14)], .03, IRON, seg=6) for a in (45, 135, 225, 315)]; b.tube(spline([st + (0, 0, .86), st + (0, 0, 2.4), pol(2.2, 212, L1 + 3.0), pol(wall(L1 + 3.2) + .1, 212, L1 + 3.2)], 4), .085, IRON, seg=10); g.box(st + turn(32) @ np.array((0, -.325, .42)), (.12, .012, .09), (2.2, .8, .2), turn(32), a=0); b.lathe([(.12, .82), (.15, .84), (.16, .96), (.10, 1.03), (.03, 1.05), (.03, 1.09), (0, 1.10)], st + (.08, .05, 0), TEAL, seg=18)                             # stove and kettle
    put(pol(0, 0, L2), 0, [((0, 0, .80), (.72, .50, .035), PLANK, None), ((0, 0, .74), (.66, .44, .03), PLANK2, None)] + [((sx * .60, sy * .40, .37), (.045, .045, .37), PLANK2, None) for sx in (-1, 1) for sy in (-1, 1)] + [((-.04, .02, .840), (.55, .37, .004), CREAM, R(0, 0, 5)), ((-.16, .10, .846), (.17, .12, .003), (.30, .45, .30), R(0, 0, 30)), ((.20, -.10, .846), (.10, .08, .003), (.30, .45, .30), R(0, 0, 12)), ((.45, .24, .87), (.03, .16, .012), BRASS, R(0, 0, 40))])
    b.lathe([(.0, 0), (.10, .0), (.10, .05), (.085, .06), (0, .06)], (.40, -.25, L2 + .84), BRASS, seg=18); lantern(b, g, (-.52, -.32, L2 + 1.02)); c = pol(wall(L2 + 1.7) - .06, 330, L2 + 1.75); Q = turn(330); b.lathe([(.0, -.05), (.27, -.05), (.29, -.02), (.27, .02), (.24, .025), (0, .025)], c, LOG2, seg=26, rot=Q @ R(-90)); b.lathe([(.235, .026), (.235, .030), (0, .030)], c, CREAM, seg=26, rot=Q @ R(-90)); [b.box(c + Q @ (R(0, a) @ np.array((0, .036, l / 2))), (.011, .004, l / 2), IRON, Q @ R(0, a), bev=.002) for a, l in ((50, .13), (175, .19))]
    put(pol(wall(L2 + 1.4) - .05, 352, L2 + 1.55), 352, [((0, 0, 0), (.62, .02, .42), LOG2, None), ((0, .025, 0), (.56, .008, .36), (.30, .46, .50), None), ((-.05, .034, .03), (.24, .005, .17), (.42, .44, .22), R(0, 20)), ((.28, .034, -.18), (.08, .005, .06), (.42, .44, .22), None)])
    # ---- balcony on the second floor, looking over the island
    BA = -90 + BD * 360 / S + 360 / S / 2; r0, r1 = rad(L2) - .05, rad(L2) + 1.45; lo, hi = BA - 52, BA + 52; wedge(b, math.radians(lo), math.radians(hi), r0, r1, L2 - .16, L2 - .001, GREY, 20, a=.03); b.tube([pol(r1 + .02, a, L2 - .08) for a in np.linspace(lo, hi, 25)], .09, TRIM, seg=7)
    for a in np.linspace(lo + 5, hi - 5, 9): z = L2; b.tube([pol(rad(z - 1.3) - .03, a, z - 1.35), pol(rad(z) + .55, a, z - .66), pol(r1 - .10, a, z - .17)], [.075, .065, .055], TRIM, seg=6); b.tube(spline([pol(rad(z - .5), a, z - .55), pol(rad(z) + .30, a, z - .50), pol(rad(z) + .34, a, z - .26), pol(rad(z) + .16, a, z - .24)], 4), .022, TRIM, seg=5)
    PT = [pol(r1 - .08, a, L2) for a in np.linspace(lo + .8, hi - .8, 22)]; PT = [pol(r0 + .1, lo + .8, L2), pol((r0 + r1) / 2, lo + .8, L2)] + PT + [pol((r0 + r1) / 2, hi - .8, L2), pol(r0 + .1, hi - .8, L2)]; [b.tube([p, p + up * 1.0], .022, TRIM, seg=6) for p in PT]; [b.tube([p + up * h for p in PT], r, TRIM, seg=6) for h, r in ((.34, .015), (.68, .015), (1.02, .034))]
    w = rad(L2 + 1) * math.pi * 3 / S; Q = turn(BA); fr = pol(rad(L2 + 1) - .12, BA, L2); [b.box(fr + Q @ np.array((s * (w + .02), 0, 1.0)), (.07, .22, 1.04), TEAL, Q) for s in (-1, 1)]; b.box(fr + up * 2.07, (w + .20, .26, .09), TEAL, Q); b.box(fr + Q @ np.array((0, -.42, 2.24)), (w + .34, .42, .03), BAND, Q @ R(12)); q = fr + Q @ np.array((w, -.14, 0)); T = Q @ R(0, 0, -100); b.box(q + T @ np.array((-.44, 0, 1.02)), (.43, .032, .98), TEAL, T, a=.05); [b.box(q + T @ np.array((-.44, 0, h)), (.30, .042, .30), np.array(TEAL) * .72, T, a=.04) for h in (.52, 1.42)]; b.lathe([(.018, -.07), (.036, -.06), (.018, -.045), (.018, .045), (.036, .06), (.018, .07)], q + T @ np.array((-.80, 0, 1.02)), BRASS, seg=10, rot=T @ R(90)); lantern(b, g, tuple(pol(rad(L2 + 2) + .34, BA - 17, L2 + 1.98))); b.tube([pol(rad(L2 + 2) - .02, BA - 17, L2 + 2.16), pol(rad(L2 + 2) + .34, BA - 17, L2 + 2.20)], .018, IRON, seg=5)
    # ---- gallery on two rows of brackets
    GR = 4.80; rin = wall(D); da3 = F3[1] / 29; op = e3 - 11.6 * da3; r2 = math.radians
    for k in range(52): a = k * 2 * math.pi / 52; wedge(b, a + .003, a + 2 * math.pi / 52 - .003, rin + .02, GR, D - .14, D - .004 * b.rs.rand(), np.array(GREY) * (.92 + .16 * b.rs.rand()), 1, a=.04)
    b.lathe([(GR - .10, D - .30), (GR + .06, D - .28), (GR + .14, D - .20), (GR + .14, D + .02), (GR + .02, D + .06), (GR - .08, D + .06)], (0, 0, 0), TRIM, seg=64); b.lathe([(rad(D) - .02, D - .95), (rad(D) + .14, D - .92), (rad(D) + .20, D - .74), (rad(D) + .40, D - .58), (rad(D) + .44, D - .40), (rad(D) + .44, D - .13)], (0, 0, 0), WHITE, seg=60)
    for i in range(26): a = i * 360 / 26 + 3; b.tube([pol(rad(D - 1.7) + .02, a, D - 1.5), pol(rad(D) + .72, a, D - .92), pol(GR - .22, a, D - .22)], [.085, .075, .06], TRIM, seg=6); b.tube(spline([pol(rad(D) + .18, a, D - .55), pol(rad(D) + .66, a, D - .60), pol(rad(D) + .80, a, D - .34), pol(rad(D) + .56, a, D - .26)], 4), .024, TRIM, seg=5)
    for i in range(48): a = i * 7.5; b.tube([pol(GR - .10, a, D), pol(GR - .10, a, D + 1.04)], .036 if i % 6 == 0 else .017, TRIM, seg=6); b.lathe([(.05, 0), (.065, .05), (.045, .10), (0, .12)], pol(GR - .10, a, D + 1.05), BRASS, seg=10) if i % 6 == 0 else None
    for z, r in ((.14, .018), (.56, .018), (.88, .018), (1.06, .038)): b.tube([pol(GR - .10, a, D + z) for a in np.linspace(0, 360, 73)], r, TRIM, seg=6, cap=False)
    for i in range(24): a0 = i * 15; b.tube(spline([pol(GR - .10, a0 + 1.5, D + .16), pol(GR - .10, a0 + 7.5, D + .52), pol(GR - .10, a0 + 13.5, D + .16)], 5), .011, TRIM, seg=4)
    # ---- lamp room: boards, low wall, diagonal glazing, a doorway past the head of the stairs
    CR, H2 = 2.86, 3.7; dr, hw = 217, 11.5; storey_ = [wedge(b, r2(a), r2(a + 6.9), 1.42, rin + .06, D - .10, D, PLANK if i % 2 else PLANK2, 2, a=.14) for i, a in enumerate(np.arange(e3, op + 360 - 6.8, 7))]; wedge(b, 0, 2 * math.pi, 0, 1.44, D - .10, D, PLANK, 36, a=.03)
    pts = [pol(1.44, a, D) for a in np.linspace(op, e3 - 2, 9)] ; pts = [pol(rin - .06, op, D), pol(2.1, op, D)] + pts; [b.tube([p, p + up * .94], .020, IRON, seg=6) for p in pts]; [b.tube([p + up * h for p in pts], r, c, seg=6) for h, r, c in ((.94, .032, BRASS), (.48, .014, IRON))]
    wedge(b, r2(dr + hw), r2(dr + 360 - hw), CR - .08, CR + .08, D, D + .86, WHITE, 48, a=.03); wedge(b, r2(dr + hw) - .01, r2(dr + 360 - hw) + .01, CR - .14, CR + .14, D + .86, D + .94, TRIM, 48, a=.03); n = 24; AN = [dr + hw + (360 - 2 * hw) * i / n for i in range(n + 1)]
    for i in range(16): a = dr + hw + (360 - 2 * hw) * (i + .5) / 16; b.box(pol(CR + .085, a, D + .43), (.36, .012, .27), np.array(WHITE) * .82, turn(a), bev=.008, a=.03)
    for i, a in enumerate(AN): b.tube([pol(CR, a, D + (0 if i in (0, n) else .9)), pol(CR, a, D + H2)], .055 if i % 4 == 0 else .030, TRIM, seg=7)
    for i in range(n): h0, h1 = D + .94, D + H2 - .05; b.tube([pol(CR, AN[i], h0), pol(CR, AN[i + 1], (h0 + h1) / 2), pol(CR, AN[i], h1)], .013, TRIM, seg=4); b.tube([pol(CR, AN[i + 1], h0), pol(CR, AN[i], (h0 + h1) / 2), pol(CR, AN[i + 1], h1)], .013, TRIM, seg=4); gl.add([pol(CR, AN[i], h0), pol(CR, AN[i + 1], h0), pol(CR, AN[i + 1], h1), pol(CR, AN[i], h1)], [pol(1, (AN[i] + AN[i + 1]) / 2)] * 4, [(.75, .85, .85)] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
    for z in (D + 2.32,): b.tube([pol(CR, a, z) for a in np.linspace(dr + hw, dr + 360 - hw, 49)], .020, TRIM, seg=5, cap=False)
    Q = turn(dr); q = pol(CR, dr + hw, D); T = Q @ R(0, 0, 102); b.box(pol(CR, dr, D + 2.36), (.60, .10, .06), TRIM, Q); b.box(q + T @ np.array((-.54, 0, 1.14)), (.52, .030, 1.12), TEAL, T, a=.04); b.box(q + T @ np.array((-.54, 0, 1.62)), (.34, .038, .44), GLASS, T, a=.02); b.lathe([(.018, -.07), (.036, -.06), (.018, -.045), (.018, .045), (.036, .06), (.018, .07)], q + T @ np.array((-.98, 0, 1.05)), BRASS, seg=10, rot=T @ R(90))
    # ---- the lens: rings of prisms with eight bull's eyes in a brass cage, on a clockwork pedestal
    b.lathe([(.92, 0), (.92, .10), (.80, .16), (.74, .24), (.70, .62), (.78, .70), (1.02, .76), (1.06, .84), (1.06, .90), (0, .92)], (0, 0, D), BRASS, seg=40); [b.box(pol(.735, a, D + .43), (.13, .016, .13), (.30, .17, .05), turn(a), bev=.01) for a in range(0, 360, 45)]; b.lathe([(.17, 0), (.20, .02), (.20, .05), (.05, .07), (0, .07)], pol(.76, 290, D + .43), IRON, seg=16, rot=turn(290) @ R(90)); z0 = .98; HL = 2.05; prof = [(.30, z0 - .02)]
    for k in range(17): f = (k + .5) / 17; r = .56 + .40 * math.sin(f * math.pi) ** .7; prof += [(r + .05, z0 + f * HL - .055), (r - .055, z0 + f * HL + .045)]
    g.lathe([(r, D + z) for r, z in prof + [(.24, z0 + HL + .04)]], (0, 0, 0), (3.4, 2.4, 1.1), seg=48, a=0)
    for k in range(8):
        a = k * 45 + 22.5; Q = turn(a) @ R(90); c = pol(.99, a, D + z0 + HL / 2); g.lathe([(.36, -.02), (.36, .02), (.30, .05), (.29, .02), (.23, .06), (.22, .03), (.15, .075), (0, .10)], c, (4.2, 3.1, 1.6), seg=24, rot=Q, a=0); b.lathe([(.36, -.03), (.405, -.03), (.405, .045), (.36, .045)], c, BRASS, seg=24, rot=Q); b.tube(spline([pol(1.0, k * 45, D + .90), pol(1.10, k * 45, D + z0 + HL * .5), pol(.80, k * 45, D + z0 + HL * .92), pol(.34, k * 45, D + z0 + HL + .12)], 6), .022, BRASS, seg=6)
    b.lathe([(.40, HL + z0 + .02), (.42, HL + z0 + .08), (.18, HL + z0 + .24), (.10, HL + z0 + .36), (.10, H2 + .05)], (0, 0, D), BRASS, seg=26); [b.tube([pol(1.075, a, D + z0 + h) for a in np.linspace(0, 360, 41)], .018, BRASS, seg=5, cap=False) for h in (HL * .5 - .44, HL * .5 + .44)]
    # ---- roof: gutter, ribs, ball vent, rail, lightning rod and a monkey for a weather vane
    T0 = D + H2; b.lathe([(0, T0 - .02), (CR - .02, T0 - .02)][::-1], (0, 0, 0), (.30, .28, .25), seg=40); wedge(b, 0, 2 * math.pi, CR - .16, CR + .16, T0 - .10, T0 + .10, TRIM, 48, a=.03); RP = [(CR + .42, T0 + .02), (CR + .50, T0 + .06), (CR + .50, T0 + .15), (CR + .10, T0 + .40), (2.35, T0 + .90), (1.65, T0 + 1.42), (1.0, T0 + 1.78), (.52, T0 + 1.94), (.46, T0 + 2.02)]; b.lathe(RP, (0, 0, 0), BAND, seg=48); b.lathe([(CR + .10, T0 - .02), (CR + .42, T0 + .02)], (0, 0, 0), WHITE, seg=48)
    for i in range(16): a = i * 22.5; b.tube([pol(r + .01, a, z + .02) for r, z in RP[2:]], .034, np.array(BAND) * .72, seg=5); b.box(pol(CR + .54, a, T0 + .10), (.045, .06, .10), BRASS, turn(a), bev=.02)
    b.tube([pol(1.72, a, T0 + 1.72) for a in np.linspace(0, 360, 41)], .020, TRIM, seg=5, cap=False); [b.tube([pol(1.70, a, T0 + 1.38), pol(1.72, a, T0 + 1.72)], .016, TRIM, seg=5) for a in range(0, 360, 30)]
    b.lathe([(.46, 2.02), (.46, 2.16), (.38, 2.20), (.36, 2.36), (.50, 2.50), (.54, 2.66), (.46, 2.84), (.26, 2.98), (.10, 3.04), (.08, 3.16), (.0, 3.18)], (0, 0, T0), BRASS, seg=26); V0 = T0 + 3.1; b.tube([(0, 0, V0), (0, 0, V0 + 2.2)], [.036, .012], IRON, seg=6)
    for v, c in (((.62, 0), BRASS), ((-.62, 0), BRASS), ((0, .62), BRASS), ((0, -.62), BRASS)): b.tube([(0, 0, V0 + .45), (*v, V0 + .45)], .013, IRON, seg=5); b.box((*(np.array(v) * 1.08), V0 + .45), (.05, .05, .07), c, bev=.02)
    y0 = V0 + 1.0; b.tube([(-.85, 0, y0), (.85, 0, y0)], .016, IRON, seg=5); b.add([(.82, 0, y0 + .15), (1.15, 0, y0), (.82, 0, y0 - .15)] * 2, [(0, 1, 0)] * 3 + [(0, -1, 0)] * 3, [BRASS] * 6, [(0, 0)] * 6, [(0, 2, 1), (3, 4, 5)]); b.blob((-.10, 0, y0 + .24), (.20, .05, .15), BRASS, sub=2, amp=0); b.blob((.14, 0, y0 + .40), (.11, .05, .11), BRASS, sub=2, amp=0); [b.tube([(x, 0, y0 + .20), (x + d, 0, y0 + .02)], .022, BRASS, seg=6) for x, d in ((-.22, -.03), (-.14, .04), (.02, .02), (.08, .07))]; b.tube(spline([(-.28, 0, y0 + .28), (-.52, 0, y0 + .30), (-.62, 0, y0 + .52), (-.46, 0, y0 + .62), (-.40, 0, y0 + .48)], 5), .016, BRASS, seg=6)
    # ---- on the gallery: fog horns towards the sea, a hoist with a crate, a locker
    for a in (76, 104):
        Q = turn(a); o = pol(4.05, a, D); b.box(o + up * .42, (.16, .16, .42), TRIM, Q, bev=.02); b.lathe([(.05, 0), (.07, .25), (.10, .55), (.17, .82), (.30, 1.02), (.33, 1.04), (.30, 1.00), (.15, .80), (.06, .50), (0, .48)], o + up * .98, BAND, seg=22, rot=Q @ R(82)); b.lathe([(.12, -.10), (.13, .10), (.05, .12)], o + up * .98, BRASS, seg=16, rot=Q @ R(82))
    a = -18; o = pol(4.30, a, D); Q = turn(a); b.tube([o, o + up * 2.35], .07, TRIM, seg=9); b.tube([o + up * 2.25, pol(6.1, a, D + 2.55)], .055, TRIM, seg=8); b.tube([o + up * 1.2, pol(5.45, a, D + 2.42)], .035, TRIM, seg=6); b.lathe([(.13, -.04), (.15, -.03), (.10, 0), (.15, .03), (.13, .04)], pol(6.02, a, D + 2.36), IRON, seg=16, rot=Q @ R(0, 90)); b.tube([pol(6.15, a, D + 2.36), pol(6.15, a, D - 5.2)], .014, (.52, .42, .26), seg=5); b.tube([pol(5.9, a, D + 2.36), pol(4.42, a, D + .8)], .014, (.52, .42, .26), seg=5); b.lathe([(.11, -.14), (.11, .14)], o + up * .85 + Q @ np.array((0, -.12, 0)), LOG2, seg=14, rot=Q @ R(0, 90)); c = pol(6.15, a, D - 5.85); b.box(c, (.34, .34, .30), PLANK, Q, bev=.02); [b.box(c + Q @ np.array((sx * .30, sy * .345, 0)), (.045, .02, .30), PLANK2, Q) for sx in (-1, 1) for sy in (-1, 1)]; [b.tube([c + Q @ np.array((sx * .32, sy * .32, .30)), c + up * .66], .012, (.52, .42, .26), seg=4) for sx in (-1, 1) for sy in (-1, 1)]
    # ---- keeper's hut: plastered walls, one door and three windows, shingles
    ox, oy, hx, hy, hh = 7.9, 2.2, 1.9, 1.55, 2.45; C0 = np.array((ox, oy, 0.)); b.box(C0 + (0, 0, -1.55), (hx + .35, hy + .35, 1.63), STONE, bev=.06)
    floor(b, ox - hx, ox + hx, oy - hy, oy + hy, .12)
    def pwall(p, q, ops):
        p, q = np.array((*p, 0.)), np.array((*q, 0.)); L = np.linalg.norm(q - p); d = (q - p) / L; Q = R(0, 0, math.degrees(math.atan2(d[1], d[0]))); cuts = [0] + sorted(x for o in ops for x in o[:2]) + [L]
        def seg_(s, e, z0, z1):
            if e - s > .01 and z1 - z0 > .01: b.box(C0 + p + d * (s + e) / 2 + up * (z0 + z1) / 2, ((e - s) / 2, .11, (z1 - z0) / 2), WHITE, Q, bev=.004, a=.05)
        for s, e in zip(cuts, cuts[1:]):
            o = next((o for o in ops if abs(o[0] - s) < 1e-6 and abs(o[1] - e) < 1e-6), None)
            if o is None: seg_(s, e, .1, hh + .12)
            else:
                seg_(s, e, .1, o[2]); seg_(s, e, o[3], hh + .12); m_ = C0 + p + d * (s + e) / 2; z0, z1 = o[2:]; w_ = (e - s) / 2; [b.box(m_ + d * sg * w_ + up * (z0 + z1) / 2, (.05, .15, (z1 - z0) / 2 + .05), TEAL, Q) for sg in (-1, 1)]; b.box(m_ + up * z1, (w_ + .10, .16, .05), TEAL, Q)
                if z0 > .2: b.box(m_ + up * (z0 - .02), (w_ + .14, .20, .04), GREY, Q); b.box(m_ + up * (z0 + z1) / 2, (.02, .03, (z1 - z0) / 2), WHITE, Q); b.box(m_ + up * (z0 + z1) / 2, (w_, .03, .02), WHITE, Q); gl.box(m_ + up * (z0 + z1) / 2, (w_, .006, (z1 - z0) / 2), (.75, .85, .85), Q, a=0)
    pwall((-hx, -hy), (hx, -hy), [(.55, 1.60, .1, 2.12), (2.35, 3.20, .95, 1.75)]); pwall((-hx, hy), (hx, hy), [(1.4, 2.4, .95, 1.75)]); pwall((-hx, -hy), (-hx, hy), []); pwall((hx, -hy), (hx, hy), [(1.05, 2.0, .95, 1.75)])
    gable(b, ox - hx, ox + hx, oy - hy, oy + hy, hh + .1, 1.15, over=.40, c=(BAND, tuple(np.array(BAND) * .78)), n=6); [gablewall(b, x, oy - hy, oy + hy, hh + .12, 1.08) for x in (ox - hx, ox + hx)]; b.box(C0 + (1.35, .95, 3.35), (.26, .26, .95), BLOCK, bev=.04); b.box(C0 + (1.35, .95, 4.32), (.32, .32, .06), GREY, bev=.02); b.lathe([(.10, 0), (.12, .28), (.09, .30)], C0 + (1.35, .95, 4.36), (.42, .18, .10), seg=12)
    q = C0 + (-hx + .55, -hy - .02, 0); T = R(0, 0, -108); b.box(q + T @ np.array((.50, 0, 1.12)), (.49, .03, 1.0), TEAL, T, a=.05); [b.box(q + T @ np.array((.50, 0, z)), (.46, .04, .05), np.array(TEAL) * .72, T) for z in (.35, 1.12, 1.85)]; lantern(b, g, tuple(C0 + (.02, -hy - .30, 2.0))); b.tube([C0 + (.02, -hy - .05, 2.18), C0 + (.02, -hy - .30, 2.20)], .016, IRON, seg=5); b.box(C0 + (-hx + 1.08, -hy - .45, .03), (.62, .34, .07), GREY, bev=.03)
    b.box(C0 + (1.0, .95, .50), (.55, .30, .40), STONE, bev=.05); g.box(C0 + (1.0, .645, .45), (.22, .01, .16), (2.4, .9, .22), a=0); b.box(C0 + (-1.15, 1.05, .82), (.60, .30, .03), PLANK); [b.box(C0 + (-1.15 + sx * .52, 1.05 + sy * .22, .45), (.035, .035, .34), PLANK2) for sx in (-1, 1) for sy in (-1, 1)]; [b.box(C0 + (-1.5 + .22 * k, 1.10, .92 + .02 * (k % 2)), (.05, .12, .08 + .02 * (k % 2)), (BAND, TEAL, BRASS, CREAM)[k % 4]) for k in range(4)]
    # ---- round the foot: anchor, flagpole, net floats, rope, life ring, drainpipe
    o = pol(6.55, -138, .10); Q = R(0, 0, 40); b.tube([o + (0, 0, .02), o + Q @ np.array((0, .35, 1.62))], .065, IRON, seg=9); b.tube([o + Q @ np.array((-.52, .33, 1.42)), o + Q @ np.array((.52, .33, 1.42))], .045, IRON, seg=8); b.tube(spline([o + Q @ np.array(p) for p in ((-.62, .10, .58), (-.42, .02, .20), (0, 0, .03), (.42, .02, .20), (.62, .10, .58))], 5), .065, IRON, seg=9); [b.box(o + Q @ np.array((s * .62, .11, .58)), (.13, .05, .13), IRON, Q @ R(0, s * 35), bev=.03) for s in (-1, 1)]; b.tube([o + Q @ (np.array((0, .36, 1.74)) + np.array((math.cos(t), 0, math.sin(t))) * .11) for t in np.linspace(0, 2 * math.pi, 13)], .024, IRON, seg=6, cap=False)
    o = pol(7.05, -42, .08); b.lathe([(.22, 0), (.20, .22), (.10, .30)], o, BLOCK, seg=14); b.tube([o, o + up * 7.2], [.065, .038], WHITE, seg=9); b.lathe([(.03, 0), (.08, .05), (.08, .10), (0, .15)], o + up * 7.2, BRASS, seg=12); fv, fn, fc, ff = [], [], [], []
    for i in range(9):
        for k in range(5): x = i / 8 * 1.7; fv.append(o + (.05 + x * .92, math.sin(i * 1.1) * .13 * (i / 8) ** .5 + x * .25, 6.95 - k * .24 - .10 * (i / 8))); fn.append((-.2, -1, 0)); fc.append(BAND if (i < 4) == (k < 2) else WHITE)
    for i in range(8):
        for k in range(4): q = i * 5 + k; ff.append((q, q + 1, q + 6, q + 5))
    b.add(fv, fn, fc, [(0, 0)] * 45, ff); b.add(fv, [(.2, 1, 0)] * 45, fc, [(0, 0)] * 45, ff)
    for k in range(4): p = pol(rad(1.1) + .62 + .24 * (k % 2), -56 + k * 6, .32 + .34 * (k // 3)); b.lathe([(.02, -.25), (.15, -.20), (.21, -.05), (.21, .05), (.15, .20), (.03, .25), (.03, .30), (0, .31)], p, (BAND, CREAM, TEAL, BAND)[k], seg=16, rot=R(12 * k, 9 * k))
    [b.tube([pol(6.4, -118) + np.array((math.cos(t) * .30, math.sin(t) * .30, .15 + k * .07)) for t in np.linspace(0, 2 * math.pi, 19)], .040, (.52, .42, .26), seg=7, cap=False) for k in range(4)]
    b.tube([pol(rad(z) + .09, -150, z) for z in np.linspace(D - 1.6, 2.0, 12)] + [pol(rad(.6) + .22, -150, .5), pol(rad(.6) + .42, -150, .22)], .052, TRIM, seg=8); [b.tube([pol(rad(z) - .02, -150, z), pol(rad(z) + .16, -150, z)], .07, TRIM, seg=8) for z in (3.2, 6.4, 9.6, 12.8, 15.6)]
    c = pol(rad(1.6) + .09, -64.5, 1.62); Q = turn(-64.5); [b.tube([c + Q @ (np.array((math.cos(t), 0, math.sin(t))) * .33) for t in np.linspace(q * math.pi / 4, (q + 1) * math.pi / 4, 5)], .078, BAND if q % 2 else WHITE, seg=9, a=.02) for q in range(8)]
    print('LIGHT vertices', len(b.V), 'faces', len(b.F)); done('Lighthouse', [('Solid', b), ('Glow', g), ('Glass', gl)], 27, d=(.55, -1, .10), dist=1.75, ao=dict(reach=1.2, rays=20))
if not ONLY or 'Lighthouse' in ONLY: lighthouse()

# ================================================================= the laboratory in the middle of the island (front -Y, blown open at +X +Y)
CONC, CONC2, TILE, TILE2, STEEL = (.40, .41, .40), (.34, .35, .345), (.52, .62, .60), (.42, .54, .53), (.26, .29, .32); HAZ, GREEN, REDL, COLD = (.85, .55, .03), (.25, 2.6, 1.0), (3.6, .22, .10), (1.7, 2.3, 2.6)
FONT = {'L': ('10000', '10000', '10000', '10000', '11110'), 'A': ('01100', '10010', '11110', '10010', '10010'), 'B': ('11100', '10010', '11100', '10010', '11100'), '0': ('01100', '10010', '10010', '10010', '01100'), '7': ('11110', '00010', '00100', '01000', '01000'), 'E': ('11110', '10000', '11100', '10000', '11110'), 'X': ('10010', '10010', '01100', '10010', '10010'), 'I': ('11100', '01000', '01000', '01000', '11100'), 'T': ('11100', '01000', '01000', '01000', '01000'), ' ': ('00000',) * 5}
def write(b, text, o, u, v, s, c, d=.012):
    """Block letters: o lower left corner, u to the right, v up, s size of one block."""
    o, u, v = (np.array(k, float) for k in (o, u, v)); n = np.cross(u, v); Q = np.c_[u, v, n]
    for ch in text:
        w = 5 if ch not in 'IT ' else 4 if ch != ' ' else 3
        for r, row in enumerate(FONT[ch]):
            for k, bit in enumerate(row):
                if bit == '1': b.box(o + u * (k + .5) * s + v * (4.5 - r) * s, (s * .52, s * .52, d), c, Q, bev=.002, a=.03)
        o = o + u * w * s
def lab():
    reset(); b, g, gl, d = Build(61), Build(62), Build(63), Build(64); X, Y, H, F, T = 5.6, 4.1, 3.3, .20, .13; rs = b.rs
    b.box((0, 0, F / 2 - .60), (X + .7, Y + .7, F / 2 + .60), CONC2, bev=.05, a=.02)
    for i in range(10):                                                                       # floor tiles, a few cracked or missing
        for j in range(7):
            x, y = -X + .56 + i * 1.12, -Y + .585 + j * 1.17
            if rs.rand() > .06: b.box((x, y, F + .012 - .02 * (rs.rand() < .1)), (.545, .570, .016), TILE2 if (i + j) % 2 else TILE, R((rs.rand() - .5) * (4 if rs.rand() < .08 else 0)), bev=.008, a=.08)
    def wall(p, q, ops, nrm):
        """ops: (start, end, z0, z1). Concrete panels outside, tiles and a yellow line inside; nrm points outwards."""
        p, q, nrm = np.array((*p, 0.)), np.array((*q, 0.)), np.array((*nrm, 0.)); L = np.linalg.norm(q - p); u = (q - p) / L; Q = np.c_[u, nrm if np.linalg.det(np.c_[u, nrm, (0, 0, 1)]) > 0 else -nrm, (0, 0, 1)]; cut = sorted({0., L, *[o for a in ops for o in a[:2]], *np.arange(1.4, L - .3, 1.4)}); cut = [cut[0]] + [k for k, m in zip(cut[1:], cut) if k - m > .02]
        for s, e in zip(cut, cut[1:]):
            m = (s + e) / 2; free = [(F, F + H)]
            for a, c, z0, z1 in ops:
                if a - .01 < m < c + .01: free = [r for z in free for r in ((z[0], min(z[1], F + z0)), (max(z[0], F + z1), z[1])) if r[1] - r[0] > .02]
            for z0, z1 in free:
                b.box(p + u * m + (0, 0, (z0 + z1) / 2), ((e - s) / 2 - .006, T, (z1 - z0) / 2), CONC, Q, bev=.018, a=.10); lo = min(z1, F + 1.45)
                if lo - z0 > .1: b.box(p + u * m - nrm * (T + .008) + (0, 0, (z0 + lo) / 2), ((e - s) / 2 - .004, .012, (lo - z0) / 2), TILE, Q, bev=.006, a=.05)
                if z0 < F + 1.5 < z1: b.box(p + u * m - nrm * (T + .012) + (0, 0, F + 1.50), ((e - s) / 2, .012, .035), HAZ, Q, bev=.004, a=.03)
                if z0 < F + .2: b.box(p + u * m + nrm * (T + .012) + (0, 0, F + .10), ((e - s) / 2, .020, .16), CONC2, Q, bev=.01, a=.06)
        for a, c, z0, z1 in ops:
            if z0 > .3:                                                                        # window: steel frame, bars, some of the glass still in it
                for z in (z0, z1): b.box(p + u * (a + c) / 2 + (0, 0, F + z), ((c - a) / 2 + .05, T + .05, .045), STEEL, Q, bev=.01)
                for s in (a, c, (a + c) / 2): b.box(p + u * s + (0, 0, F + (z0 + z1) / 2), (.040 if s != (a + c) / 2 else .022, T + .04, (z1 - z0) / 2), STEEL, Q, bev=.01)
                for h in (0, 1):
                    m0 = a + (c - a) * h / 2; w = (c - a) / 2
                    for k in range(5): x0, x1 = m0 + w * k / 5, m0 + w * (k + 1) / 5; y0, y1 = [F + z0 + (z1 - z0) * (.15 + .75 * abs(math.sin(m0 * 9 + (k + e_) * 1.7))) for e_ in (0, 1)]; V = [p + u * x0 + (0, 0, F + z0), p + u * x1 + (0, 0, F + z0), p + u * x1 + (0, 0, y1), p + u * x0 + (0, 0, y0)]; gl.add(V, [nrm] * 4, [(.5, .8, .8)] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
            else:                                                                              # doorway
                for s, sg in ((a, 1), (c, -1)): b.box(p + u * (s + sg * .05) + (0, 0, F + z1 / 2), (.06, T + .06, z1 / 2), STEEL, Q, bev=.012)
                b.box(p + u * (a + c) / 2 + (0, 0, F + z1 + .05), ((c - a) / 2 + .04, T + .06, .07), STEEL, Q, bev=.012)
    wall((-X, -Y), (X, -Y), [(4.65, 6.55, 0, 2.35), (1.0, 3.2, 1.15, 2.25), (8.0, 10.2, 1.15, 2.25)], (0, -1)); wall((-X, -Y), (-X, Y), [(2.9, 5.0, 0, 2.35), (.8, 2.0, 1.15, 2.25)], (-1, 0)); wall((-X, Y), (6.4 - X + .0, Y), [(1.6, 3.8, 1.15, 2.25)], (0, 1)); wall((X, -Y), (X, .5), [(1.4, 3.2, 1.15, 2.25)], (1, 0))
    # the blast: torn wall ends, bent reinforcement, rubble thrown outwards
    for (x, y), dx, n in (((6.4 - X, Y), (1, 0), 3), ((X, .5), (0, 1), 3)):
        for k in range(n):
            q = np.array((x + dx[0] * (.18 + k * .34), y + dx[1] * (.18 + k * .34), 0)); h = (2.5, 1.35, .55)[k] * (.9 + .2 * rs.rand()); b.box(q + (0, 0, F + h / 2), (.18 if dx[0] else T, T if dx[0] else .18, h / 2), CONC2, R((rs.rand() - .5) * 6, (rs.rand() - .5) * 6, (rs.rand() - .5) * 8), bev=.05, a=.12)
            for r in range(3): e = q + (0, 0, F + h - .05) + (rs.rand(3) - .5) * (.2, .2, 0); b.tube(spline([e, e + (dx[0] * .1, dx[1] * .1, .22), e + np.array((dx[0] * .34, dx[1] * .34, .30 + .2 * rs.rand())) + (rs.rand(3) - .5) * .3], 4), .011, (.30, .12, .05), seg=5)
    for k in range(34): a = math.radians(45 + (rs.rand() - .5) * 95); r = 2.0 + 5.2 * rs.rand() ** 1.3; s = .07 + .24 * rs.rand() ** 2; p = np.array((3.1 + math.cos(a) * r, 1.9 + math.sin(a) * r, 0)); inside = p[0] < X + .7 and p[1] < Y + .7; b.box(p + (0, 0, (F if inside else 0) + s * .4), (s, s * (.6 + .5 * rs.rand()), s * .55), CONC if k % 3 else TILE, R(*(rs.rand(3) * (50, 50, 180) - (25, 25, 0))), bev=s * .22, a=.14)
    # roof: slabs round a broken skylight, the blown corner missing
    zr = F + H + .13; sky = (-2.4, .2, -1.5, 1.2)
    for x0, x1, y0, y1 in ((-X - .25, sky[0], -Y - .25, Y + .25), (sky[1], 2.2, -Y - .25, Y + .25), (sky[0], sky[1], -Y - .25, sky[2]), (sky[0], sky[1], sky[3], Y + .25), (2.2, X + .25, -Y - .25, .3)):
        b.box(((x0 + x1) / 2, (y0 + y1) / 2, zr), ((x1 - x0) / 2 - .004, (y1 - y0) / 2 - .004, .13), CONC2, bev=.03, a=.08)
    for k in range(9): a = k / 8; p = np.array((2.2 + a * 3.2, 3.9 - a * 3.4, zr)); q = p + np.array((.75, .85, -.05)) * (.25 + .5 * rs.rand()); [b.tube(spline([p - (.5, .5, 0) + (rs.rand(3) - .5) * .1, p, q + (0, 0, -.35 * rs.rand())], 4), .012, (.30, .12, .05), seg=5) for _ in range(2)]
    b.box((3.25, 1.45, zr - .55), (.95, 1.0, .11), CONC2, R(31, 27, 12), bev=.04, a=.1)
    for (x0, y0), (x1, y1) in (((-X - .15, -Y - .15), (X + .15, -Y - .15)), ((-X - .15, -Y - .15), (-X - .15, Y + .15)), ((-X - .15, Y + .15), (1.6, Y + .15)), ((X + .15, -Y - .15), (X + .15, .1))): L = math.hypot(x1 - x0, y1 - y0); b.box(((x0 + x1) / 2, (y0 + y1) / 2, zr + .30), (L / 2 + .10 if y0 == y1 else .10, L / 2 - .10 if x0 == x1 else .10, .20), CONC, bev=.03, a=.05)
    for s in np.linspace(0, 1, 4): x = sky[0] + (sky[1] - sky[0]) * s; b.tube([(x, sky[2], zr + .14), (x, (sky[2] + sky[3]) / 2, zr + .62), (x, sky[3], zr + .14)], .032, STEEL, seg=6)
    b.tube([(sky[0], (sky[2] + sky[3]) / 2, zr + .62), (sky[1], (sky[2] + sky[3]) / 2, zr + .62)], .035, STEEL, seg=6)
    for x0, sg, k in ((-2.38, -1, 0), (-1.52, 1, 1), (-.65, -1, 2)): ym = (sky[2] + sky[3]) / 2; e = sky[2] if sg < 0 else sky[3]; gl.add([(x0, e, zr + .15), (x0 + .82, e, zr + .15), (x0 + .82 * (.3 + .3 * k), ym, zr + .60), (x0, ym, zr + .60)], [(0, sg * .5, .8)] * 4, [(.5, .8, .8)] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
    # on the roof: cooling unit, ducts, dish, mast with a warning light
    b.box((-4.1, -2.2, zr + .55), (.80, .60, .42), STEEL, bev=.04); b.lathe([(.40, 0), (.40, .05), (.33, .06), (.33, .02), (0, .02)], (-4.1, -2.2, zr + .97), DARK, seg=24); [b.box((-4.1, -2.2, zr + 1.005), (.36, .03, .008), STEEL, R(0, 0, k * 45), bev=.002) for k in range(4)]; [b.box((-4.1 + k * .16, -2.81, zr + .55), (.05, .015, .33), DARK, bev=.004) for k in range(-4, 5)]
    b.tube([(-4.1, -1.6, zr + .45), (-4.1, 1.4, zr + .45), (-4.1, 2.2, zr + .1)], .19, (.44, .47, .48), seg=14); [b.lathe([(.195, -.03), (.22, -.03), (.22, .03), (.195, .03)], (-4.1, y, zr + .45), STEEL, seg=16, rot=R(90)) for y in (-1.2, 0, 1.2)]
    dish = np.array((1.2, -2.8, zr + 1.25)); QD = R(-52, 0, 28); b.tube([(1.2, -2.8, zr), (1.2, -2.8, zr + 1.2)], .07, STEEL, seg=8); b.lathe([(0, 0), (.35, .05), (.70, .20), (.95, .42), (.97, .42), (.72, .16), (.36, .01), (0, -.05)][::-1], dish, (.66, .67, .64), seg=32, rot=QD); [b.tube([dish + QD @ np.array((math.cos(a) * .85, math.sin(a) * .85, .35)), dish + QD @ np.array((0, 0, .95))], .014, STEEL, seg=5) for a in (0, 2.1, 4.2)]; b.lathe([(0, 0), (.06, .02), (.06, .12), (0, .14)], dish + QD @ np.array((0, 0, .90)), RED, seg=12, rot=QD)
    m0 = np.array((4.6, -3.2, zr)); [b.tube([m0 + (math.cos(a) * .28, math.sin(a) * .28, 0), m0 + (math.cos(a) * .07, math.sin(a) * .07, 4.6)], .028, STEEL, seg=6) for a in (0, 2.09, 4.19)]
    for k in range(9): z = k * .5; r0, r1 = .28 - .21 * z / 4.6, .28 - .21 * (z + .5) / 4.6; [b.tube([m0 + (math.cos(a) * r0, math.sin(a) * r0, z), m0 + (math.cos(a + 2.09) * r1, math.sin(a + 2.09) * r1, z + .5)], .013, STEEL if k % 2 else BAND, seg=4) for a in (0, 2.09, 4.19)]
    b.lathe([(0, 0), (.12, 0), (.12, .06), (0, .06)], m0 + (0, 0, 4.6), STEEL, seg=12); g.lathe([(.08, .06), (.10, .14), (.07, .24), (0, .27)], m0 + (0, 0, 4.6), REDL, seg=14, a=0)
    # containment chambers along the back wall: two still running, the middle one shattered
    for k, x in enumerate((-4.4, -2.7, -1.0)):
        c = np.array((x, 3.0, F)); b.lathe([(.78, 0), (.78, .16), (.70, .22), (.66, .22), (.66, .34), (.60, .38), (0, .38)], c, STEEL, seg=32); b.lathe([(.60, 2.42), (.66, 2.46), (.66, 2.62), (.52, 2.70), (.52, 2.86), (.30, 2.90), (.30, 3.10)], c, STEEL, seg=32); g.lathe([(.665, .255), (.672, .28), (.665, .305)], c, GREEN if k != 1 else REDL, seg=32, a=0); [b.tube([c + (math.cos(a) * .64, math.sin(a) * .64, .3), c + (math.cos(a) * .64, math.sin(a) * .64, 2.5)], .030, STEEL, seg=7) for a in (.6, 2.54, 3.9, 5.5)]
        b.box(c + (0, -.80, .30), (.22, .05, .16), CONC2, R(-14), bev=.02); g.box(c + (-.08, -.845, .34), (.09, .010, .07), COLD, R(-14), bev=.004, a=0); write(b, '0' + '7' if k == 1 else ('0E' if k == 0 else '0B'), c + (.03, -.857, .27), (1, 0, 0), (0, .24, .97), .019, HAZ, .006)
        if k != 1:
            gl.lathe([(.585, .38), (.585, 2.44)], c, (.35, .95, .75), seg=32, a=0); d.lathe([(.55, .39), (.55, 1.9 + .15 * k), (0, 1.9 + .15 * k)], c, (.10, .90, .50), seg=28, a=0)
            for i in range(14): a = rs.rand() * 6.28; r = .42 * rs.rand() ** .5; g.lathe([(0, -.02), (.02, 0), (0, .02)], c + (math.cos(a) * r, math.sin(a) * r, .5 + 1.4 * rs.rand()), (.4, 1.7, .9), seg=7, a=0)
        else:
            for i in range(17):
                a0, a1 = i * 2 * math.pi / 17, (i + 1) * 2 * math.pi / 17; h0, h1 = [.38 + (.12 + .95 * abs(math.sin(q * 2.7 + 1)) * (.25 if 3.6 < q < 5.9 else 1)) for q in (a0, (a0 + a1) / 2)]; V = [c + (math.cos(q) * .585, math.sin(q) * .585, z) for q, z in ((a0, .38), (a1, .38), ((a0 + a1) / 2, h1), (a0, h0))]; nn = (math.cos(a0), math.sin(a0), 0); gl.add(V, [nn] * 4, [(.5, .9, .85)] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
                if i % 2: gl.add([c + (math.cos(q) * .585, math.sin(q) * .585, z) for q, z in ((a0, 2.44), (a1, 2.44), ((a0 + a1) / 2, 2.44 - .7 * rs.rand()))], [nn] * 3, [(.5, .9, .85)] * 3, [(0, 0)] * 3, [(0, 1, 2)])
            for i in range(26): a = -math.pi / 2 + (rs.rand() - .5) * 2.0; r = .8 + 1.9 * rs.rand(); s = .03 + .08 * rs.rand(); q = c + (math.cos(a) * r, math.sin(a) * r, .034); t = rs.rand() * 6; gl.add([q + (math.cos(t + o) * s, math.sin(t + o) * s, .002 * j) for j, o in enumerate((0, 2.0, 3.9))], [(0, 0, 1)] * 3, [(.6, 1, .95)] * 3, [(0, 0)] * 3, [(0, 1, 2)])
            b.tube(spline([c + (.1, 0, 2.5), c + (.18, -.2, 1.9), c + (.05, -.35, 1.5), c + (.2, -.5, 1.35)], 5), .022, DARK, seg=6)
            pts = [c + (math.cos(q) * (1.0 + .25 * math.sin(3 * q)) * 1.05, math.sin(q) * (.62 + .1 * math.sin(4 * q)) - 1.1, .031) for q in np.linspace(0, 2 * math.pi, 33)[:-1]]; d.add(pts, [(0, 0, 1)] * 32, [(.06, .50, .30)] * 32, [(0, 0)] * 32, [tuple(range(32))])
        for s, z in ((-.22, 3.0), (.22, 3.12)): b.tube(spline([c + (s, 0, 2.86), c + (s, .1, z), c + (s, .85, z), c + (s, .97, 2.6)], 5), .045, (.10, .30, .31), seg=9)
    for z, c, r in ((2.95, (.10, .30, .31), .07), (2.76, BRASS, .04), (2.62, BAND, .035)): b.tube([(-X + .22, Y - .24, F + z), (.7, Y - .24, F + z)], r, c, seg=10); [b.box((x, Y - .20, F + z), (.02, .06, r + .025), STEEL, bev=.005) for x in np.arange(-5, .8, 1.4)]
    # consoles by the front windows, a desk with papers, cages along the left, one door torn off
    def console(p, w, ang, on):
        Q = R(0, 0, ang); at = lambda *q: np.array(p) + Q @ np.array(q, float); b.box(at(0, 0, .42), (w, .34, .42), STEEL, Q, bev=.03); b.box(at(0, -.10, .88), (w, .26, .05), CONC, Q @ R(-14), bev=.02); b.box(at(0, .22, 1.22), (w, .07, .30), STEEL, Q @ R(-8), bev=.02)
        n = int(w / .30)
        for i in range(n): x = -w + (i + .5) * 2 * w / n; (g if on(i) else b).box(at(x, .138, 1.23), (w / n * .82, .010, .20), (COLD if i % 2 else GREEN) if on(i) else DARK, Q @ R(-8), bev=.004, a=0); [b.box(at(x + (k - 1.5) * .07, -.06 - .07 * r, .945 - .017 * r), (.020, .020, .010), [HAZ, RED, CREAM, (.10, .30, .31)][(i + k * 3 + r) % 4], Q @ R(-14), bev=.004, a=0) for k in range(4) for r in range(3)]
        g.lathe([(0, 0), (.02, 0), (.02, .02), (0, .03)], at(w - .08, -.02, .955), REDL, seg=8, a=0)
    console((-3.5, -3.30, F), 1.15, 180, lambda i: i != 1); console((3.5, -3.30, F), 1.15, 180, lambda i: i == 2)
    desk = np.array((3.9, -1.0, F)); b.box(desk + (0, 0, .74), (.80, .40, .03), (.44, .42, .36), R(0, 0, 8)); [b.box(desk + (s * .68, 0, .37), (.05, .34, .36), STEEL, R(0, 0, 8)) for s in (-1, 1)]; [b.box(desk + (-.4 + .16 * k, -.05 + .1 * math.sin(k * 2), .775 + k * .003), (.10, .14, .002), CREAM, R(0, 0, k * 37), bev=.001) for k in range(6)]; [b.box((2.2 + 2.0 * rs.rand(), -2.0 + 2.2 * rs.rand(), F + .034 + .001 * k), (.10, .14, .002), CREAM, R(0, 0, rs.rand() * 180), bev=.001) for k in range(9)]
    b.lathe([(0, 0), (.03, 0), (.035, .02), (.012, .03), (.012, .16), (.05, .20), (.05, .26), (0, .27)], desk + (.55, .1, .77), (.55, .57, .58), seg=14); b.box((3.6, .1, F + .30), (.22, .20, .03), (.10, .30, .31), R(74, 0, 30), bev=.02); b.tube([(3.62, .2, F + .12), (3.8, .55, F + .12)], .025, STEEL, seg=6)
    for k in range(3):                                                                         # cages
        c = np.array((4.95, -3.1 + 1.12 * k + (0 if k < 2 else .02), F)); w, h = .48, 1.05
        for sx in (-1, 1): [b.tube([c + (sx * w, sy * .50, 0), c + (sx * w, sy * .50, h)], .020, STEEL, seg=6) for sy in (-1, 1)]
        for z in (.04, h): b.box(c + (0, 0, z), (w + .02, .52, .018), STEEL, bev=.006)
        for t in np.linspace(-.42, .42, 9): b.tube([c + (w, t, .04), c + (w, t, h)], .009, STEEL, seg=5); (b.tube([c + (-w, t, .04), c + (-w, t, h)], .009, STEEL, seg=5) if k == 1 else None)
        if k != 1: Q = R(0, 0, 58 if k else 74); o = c + (-w, .5, 0); [b.tube([o + Q @ np.array((0, -t, z0)), o + Q @ np.array((0, -t, z1))], .011, STEEL, seg=5) for t, z0, z1 in [(q, .06, h - .04) for q in np.linspace(.03, .95, 9)]]; [b.tube([o + Q @ np.array((0, -.03, z)), o + Q @ np.array((0, -.95, z))], .014, STEEL, seg=5) for z in (.06, h - .04)]
        banana_ = [c + (-.1 + .05 * math.cos(q), .1 + .12 * math.sin(q), .08) for q in np.linspace(-1.2, 1.2, 7)]; b.tube(banana_, [.008, .018, .022, .024, .022, .018, .007], (.93, .62, .045), seg=8) if k == 1 else None
    # lights: two strips, one hanging by its wire; the alarm over the door
    for p, Q, on in (((-3.6, .4, F + H - .10), R(0, 0, 0), True), ((1.1, -2.6, F + H - .45), R(0, 19, 14), True)): b.box(p, (.80, .10, .035), CONC, Q, bev=.01); g.box(np.array(p) + Q @ np.array((0, 0, -.05)), (.74, .05, .020), COLD, Q, bev=.006, a=0)
    b.tube([(.45, -2.75, F + H), (.42, -2.75, F + H - .24)], .008, DARK, seg=4); b.lathe([(0, 0), (.14, 0), (.14, .05), (.11, .06)], (0, -Y - .30, F + 2.80), STEEL, seg=18); g.lathe([(.10, .06), (.11, .18), (.08, .27), (0, .30)], (0, -Y - .30, F + 2.80), REDL, seg=18, a=0); b.box((0, -Y - .22, F + 2.78), (.18, .14, .03), STEEL)
    # signs: LAB 07 in block letters, hazard stripes at the doors, one door leaf bent on its hinge
    write(b, 'LAB 07', (-4.55, -Y - T - .012, F + 2.52), (1, 0, 0), (0, 0, 1), .105, (.10, .30, .31), .022); b.box((2.65, -Y - T - .02, F + 2.75), (.45, .015, .26), HAZ, bev=.01); write(b, 'EXIT', (2.32, -Y - T - .05, F + 2.62), (1, 0, 0), (0, 0, 1), .043, DARK, .008)
    for k in range(9): b.box((-.95 + k * .237, -Y - .42, F + .006), (.06, .20, .008), HAZ if k % 2 else DARK, R(0, 0, 0), bev=.002, a=.03); b.box((-X - .42, -1.05 + k * .245, F + .006), (.20, .06, .008), HAZ if k % 2 else DARK, bev=.002, a=.03)
    for x, ang, z in ((-1.30, 62, 0), (1.45, -38, .0)): Q = R(0, 0, ang) @ R(5 if x > 0 else 0, 0, 0); o = np.array((math.copysign(.90, x), -Y - .12, F)); b.box(o + Q @ np.array((math.copysign(.44, x), 0, 1.13)), (.43, .035, 1.10), (.12, .33, .36), Q, bev=.012); b.box(o + Q @ np.array((math.copysign(.44, x), -.04, 1.55)), (.16, .010, .24), DARK, Q, bev=.004); [b.box(o + Q @ np.array((math.copysign(.44, x), -.042, z_)), (.38, .008, .035), HAZ, Q, bev=.003) for z_ in (.35, 1.02)]
    steps(b, (0, -Y - 1.36, -.10), (0, 1, 0), 2.6, .10, .34, 2, c=CONC2); steps(b, (-X - 1.36, .15 - .1, -.10), (1, 0, 0), 2.2, .10, .34, 2, c=CONC2)
    done('Lab', [('Solid', b), ('Glow', g), ('Glass', gl), ('Slime', d)], 5.4, tgt=(0, 0, 1.6), d=(.85, -1, .75), dist=2.7, ao=dict(reach=1.3, rays=26))
    if prev and (not ONLY or 'Lab' in ONLY): shoot(f'{prev}_LabIn', (-1.5, 1.5, 1.2), 5.2, [(.25, -1, .12)], size=(900, 520), lens=22, samples=24); shoot(f'{prev}_LabBack', (0, 0, 1.6), 15, [(.9, 1, .5)], size=(700, 480), lens=45, samples=20)
if not ONLY or 'Lab' in ONLY: lab()

# ================================================================= a wreck on the reef, bow up (+Y), keel at z = 0, listing to one side
def wreck():
    reset(); b, g = Build(71), Build(72); L, n = 6.2, 26; rs = b.rs; OLD, OLD2, WEED = (.20, .15, .105), (.155, .12, .09), (.07, .13, .05)
    def pt(t, u): w = 2.15 * max(0, 1 - abs(t) ** (2.6 if t > 0 else 4.5) * (1 if t > 0 else .45)) ** .75; top = 2.35 + .95 * max(t, 0) ** 2 + .55 * max(-t, 0) ** 2; keel = .55 * max(t, 0) ** 3; a = u * math.pi / 2; return np.array((math.sin(a) ** 1 * w, t * L, keel + (top - keel) * (1 - math.cos(a)) ** .72))
    for s in (-1, 1):
        for k in range(13):                                                                    # planks, with holes where the reef came through
            u0, u1 = k / 13, (k + .93) / 13; gone = [(rs.rand() * 2 - 1, .05 + .16 * rs.rand()) for _ in range(1 + (k > 8))] + ([(-.15, .24)] if s > 0 and 3 <= k <= 8 else [])
            T = np.linspace(-1, .985, n + 1)
            for t0, t1 in zip(T, T[1:]):
                m = (t0 + t1) / 2
                if any(abs(m - q) < w for q, w in gone): continue
                P = [pt(t, u * s) for t, u in ((t0, u0), (t1, u0), (t1, u1), (t0, u1))]; nn = np.cross(P[1] - P[0], P[3] - P[0]); nn = unit(nn + 1e-9); nn = nn if nn[0] * s > 0 or (abs(nn[0]) < .2 and nn[2] < 0) else -nn; c = np.array(OLD if (k + int(m * 7)) % 3 else OLD2) * (.86 + .28 * rs.rand()); wd = float(np.clip(1.1 - P[0][2] / .9, 0, 1)); c = c * (1 - wd * .6) + np.array(WEED) * wd * .6
                b.add([p + nn * .03 for p in P] + [p - nn * .03 for p in P], [nn] * 4 + [-nn] * 4, [c] * 4 + [c * .7] * 4, [(0, 0)] * 8, [(0, 1, 2, 3), (4, 7, 6, 5), ])
    for t in np.linspace(-.92, .90, 13): top = .72 + .28 * rs.rand(); [b.tube([pt(t, s * u) * (.965, 1, 1) + (0, 0, .03) for u in np.linspace(0, top, 9)], .085, OLD2, seg=6, tip=END) for s in (-1, 1)]
    b.tube([pt(t, 0) - (0, 0, .06) for t in np.linspace(-1, 1, 15)], .15, OLD2, seg=8); b.tube(spline([pt(.97, 0), pt(1, 0) + (0, .35, 1.2), pt(1, 0) + (0, .75, 2.9), pt(1, 0) + (0, 1.6, 3.5)], 5), .13, OLD, seg=8, tip=END)
    for s in (-1, 1): b.tube([pt(t, s) + (0, 0, .05) for t in np.linspace(-.98, .97, 24) if not (s > 0 and -.35 < t < .02)], .085, OLD, seg=7)
    for i in range(30):                                                                        # stern deck and what is left of the main deck
        y = -L * .93 + i * .30; w = pt(y / L, .80)[0] * .94; z = 1.62
        if y > 2.6 or (-.9 < y < 1.3 and i % 3): continue
        b.box((0 if i % 4 else (rs.rand() - .5) * .5, y, z), (w * (1 if i % 5 else .55), .135, .04), OLD if i % 3 else OLD2, R(0, (rs.rand() - .5) * 3, (rs.rand() - .5) * 2), bev=.01, a=.2)
    b.box((0, -L * .97, 2.35), (1.55, .06, .85), OLD, bev=.03); [b.box((x, -L * .97 - .07, 2.45), (.24, .02, .26), DARK, bev=.01) for x in (-.85, 0, .85)]; [b.tube([(x + s * .27, -L * .97 - .10, 2.17), (x + s * .27, -L * .97 - .10, 2.73)], .025, BRASS, seg=6) for x in (-.85, 0, .85) for s in (-1, 1)]
    b.tube([(0, .4, .2), (.25, .9, 4.2), (.62, 1.5, 6.9)], [.21, .18, .15], OLD, seg=10, tip=END); b.box((.62, 1.5, 7.0), (.12, .12, .16), OLD2, R(12, 20, 0)); b.tube([(-1.5, 1.35, 4.9), (1.9, .95, 5.5)], .09, OLD2, seg=8, tip=END); [b.tube(spline([p, (p + q) / 2 + (0, 0, -.35), q], 6), .016, (.40, .33, .20), seg=4) for p, q in ((np.array((.5, 1.3, 6.4)), np.array((0, 6.6, 3.5))), (np.array((.5, 1.3, 6.4)), pt(-.6, -1)), (np.array((1.9, .95, 5.5)), pt(-.1, 1)), (np.array((-1.5, 1.35, 4.9)), pt(.1, -1)))]
    V = [(-1.35 + 3.0 * i / 8, 1.32 - .33 * i / 8 - .30 * math.sin(i / 8 * math.pi) * (j / 4), 4.92 + .55 * i / 8 - (.25 + (1.9 + .5 * math.sin(i * 2.1)) * j / 4)) for j in range(5) for i in range(9)]; Fs = [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(4) for i in range(8) if not (j == 3 and i in (2, 5, 6))]; b.add(V + V, [(0, -1, .1)] * 45 + [(0, 1, .1)] * 45, [np.array(CREAM) * (.62 - .06 * (i % 3)) for i in range(90)], [(0, 0)] * 90, Fs + [tuple(q + 45 for q in f[::-1]) for f in Fs])
    q = np.array((0, -5.0, 1.66)); b.tube([q + (0, -.25, 0), q + (0, -.25, 1.0)], .07, OLD2, seg=8); b.tube([q + (math.cos(a) * .42, -.36, 1.0 + math.sin(a) * .42) for a in np.linspace(0, 2 * math.pi, 21)], .035, PLANK, seg=7, cap=False); [b.tube([q + (0, -.36, 1.0), q + (math.cos(a) * .56, -.36, 1.0 + math.sin(a) * .56)], .022, PLANK, seg=6) for a in np.arange(8) * math.pi / 4]
    lantern(b, g, (1.0, -5.55, 3.62)); b.tube([(1.0, -5.75, 3.2), (1.0, -5.75, 3.95), (1.0, -5.55, 3.95)], .03, IRON, seg=6)
    done('Wreck', [('Solid', b), ('Glow', g)], 7.5, tgt=(0, 0, 2), d=(1, -.8, .5), dist=2.2, ao=dict(reach=1.2, rays=22, ground=False))
if not ONLY or 'Wreck' in ONLY: wreck()

# ================================================================= the beach
def boat():
    """Clinker rowing boat, floats with its waterline at z = 0."""
    reset(); b = Build(51); L = 1.85; n, m = 18, 9; SEA, CR = (.075, .36, .42), (.86, .80, .66)
    def pt(t, u, k):
        w = .66 * max(0, 1 - abs(t) ** 2.7 * (1.0 if t < 0 else .62)) ** .8 - k * .035; keel = -.20 + .34 * abs(t) ** 3.2 + k * .035; top = .30 + .16 * abs(t) ** 2.2; a = u * math.pi / 2; return np.array((math.sin(a) * w * (1 if abs(u) < 1 else 1), t * L, keel + (top - keel) * (1 - math.cos(a)) ** .85))
    for k in (0, 1):
        G = np.array([[pt(-1 + 2 * i / n, -1 + 2 * j / (2 * m), k) for j in range(2 * m + 1)] for i in range(n + 1)]); V, N, C, F = [], [], [], []
        for i in range(n + 1):
            for j in range(2 * m + 1): du = G[min(i + 1, n), j] - G[max(i - 1, 0), j]; dv = G[i, min(j + 1, 2 * m)] - G[i, max(j - 1, 0)]; nn = unit(np.cross(du, dv) + 1e-9); nn = nn if nn @ (G[i, j] - (0, G[i, j][1], .35)) > 0 else -nn; V.append(G[i, j]); N.append(nn * (1 - 2 * k)); q = abs(j - m); C.append(np.array(CR if q >= m - 1 else SEA if k == 0 else PLANK) * (1 - .10 * (q % 2)))
        for i in range(n):
            for j in range(2 * m): q = i * (2 * m + 1) + j; F.append((q, q + 1, q + 2 * m + 2, q + 2 * m + 1))
        b.add(V, N, C, [(0, 0)] * len(V), F)
    for s in (-1, 1): b.tube([pt(t, s, 0) + (0, 0, .01) for t in np.linspace(-1, 1, 19)], .030, PLANK, seg=7)
    [b.box((0, y, .17), (w, .13, .020), PLANK) for y, w in ((-.95, .47), (0, .60), (.95, .50))]; b.box((0, 1.80, .24), (.36, .035, .20), PLANK2)
    for s in (-1, 1): b.tube([(s * .30, -1.25, .225), (s * .26, 1.05, .235)], .020, (.52, .34, .17), seg=7); b.box((s * .255, 1.32, .238), (.065, .28, .010), CR); b.box((s * .66, .28, .335), (.02, .05, .03), IRON)
    b.tube(spline([(0, -1.80, .42), (.10, -1.4, .22), (-.12, -1.1, .20), (.06, -.8, .21)], 5), .012, CR, seg=5); done('Rowboat', [('Solid', b)], 1.8, d=(.9, -1, .75), ao=dict(ground=False))
boat()
def jetty():
    """Runs from the sand at y = 0 out to y = -11; deck top at z = 0."""
    reset(); b, g = Build(52), Build(53)
    for i in range(44): b.box((0.02 * (b.rs.rand() - .5), -.125 - i * .25, -.03 + .008 * b.rs.rand()), (1.05 + .05 * b.rs.rand(), .117, .03), PLANK if i % 3 else (.42, .33, .23), R(0, 0, (b.rs.rand() - .5) * 1.2), bev=.008, a=.22)
    for x in (-.85, .85): b.tube([(x, 0, -.13), (x, -11, -.13)], .07, LOG2, seg=7, tip=END)
    for i, y in enumerate((-1.2, -3.6, -6.0, -8.4, -10.8)):
        for x in (-1.0, 1.0): h = .62 if y < -2 else .35; b.tube([(x, y, -3.6), (x, y, h)], [.095, .085], LOG2, seg=8, tip=END); b.lathe([(.098, h - .22), (.108, h - .20), (.108, h - .10), (.098, h - .08)], (x, y, 0), CREAM, seg=10)
    for x in (-1.0, 1.0): [b.tube(spline([(x, y, .48), (x, y - 1.2, .26), (x, y - 2.4, .48)], 5), .016, CREAM, seg=5) for y in (-3.6, -6.0, -8.4)]
    b.tube([(1.0, -10.8, .5), (1.0, -10.8, 1.65)], .05, LOG2, seg=7, tip=END); b.tube([(1.0, -10.8, 1.55), (.62, -10.8, 1.62)], .028, LOG, seg=6); lantern(b, g, (.64, -10.8, 1.38)); done('Jetty', [('Solid', b), ('Glow', g)], 6, tgt=(0, -5, 0), d=(1, -.9, .6), ao=dict(ground=False))
jetty()
def buoy():
    reset(); b, g = Build(54), Build(55); b.lathe([(0, -.42), (.40, -.36), (.56, -.10), (.56, .10)], (0, 0, 0), BAND, seg=22); b.lathe([(.56, .10), (.42, .22), (.34, .30)], (0, 0, 0), WHITE, seg=22); b.lathe([(.34, .30), (.24, .78)], (0, 0, 0), BAND, seg=18); b.lathe([(.24, .78), (.17, 1.16), (.20, 1.18), (.20, 1.24), (0, 1.24)], (0, 0, 0), WHITE, seg=18); b.lathe([(.59, -.03), (.62, 0), (.59, .03)], (0, 0, 0), RUB, seg=22); g.lathe([(.10, 1.24), (.12, 1.34), (.08, 1.44), (0, 1.47)], (0, 0, 0), (3.4, .5, .25), seg=12, a=0); done('Buoy', [('Solid', b), ('Glow', g)], 1.6, ao=dict(ground=False))
RUB = (.03, .03, .035); buoy()
def parasol(b, g):
    b.tube([(0, 0, -.3), (.10, 0, 2.25)], .028, (.80, .74, .62), seg=8); n = 16; top = np.array((.105, 0, 2.38)); rr = 1.45
    rim = lambda j, k=1.: top + np.array((math.cos(j * 2 * math.pi / n) * rr * k, math.sin(j * 2 * math.pi / n) * rr * k, -.62 * k ** 1.6 - (.04 if j % 2 else 0) * k))
    for j in range(n):
        c = np.array((.92, .22, .10) if j // 2 % 2 else (.95, .86, .66))
        for ks, ke in ((0.02, .55), (.55, 1.)):
            q = [rim(j, ks), rim(j + 1, ks), rim(j + 1, ke), rim(j, ke)]; nn = unit(np.cross(q[2] - q[0], q[3] - q[1])); nn = nn if nn[2] > 0 else -nn; b.add(q, [nn] * 4, [c] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)]); b.add([p - nn * .012 for p in q], [-nn] * 4, [c * .62] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
    b.lathe([(0, -.04), (.05, 0), (.03, .06), (0, .09)], top, BRASS, seg=10); b.box((-.95, -.15, .025), (.42, .92, .018), (.10, .42, .50), R(0, 0, 8), bev=.01); [b.box((-.95 + .02 * s, -.15 + .30 * s, .046), (.40, .07, .004), (.95, .86, .66), R(0, 0, 8), bev=.002) for s in (-2, -1, 0, 1, 2)]
    b.lathe([(0, 0), (.13, 0), (.16, .22), (.15, .23)], (.95, .55, 0), (.95, .62, .10), seg=16); b.lathe([(.13, .19), (0, .20)], (.95, .55, 0), (.78, .62, .36), seg=14); b.tube(spline([(.80, .55, .22), (.95, .55, .44), (1.10, .55, .22)], 5), .009, WHITE, seg=5)
prop('Parasol', parasol, 2.4)

# ================================================================= the stepped temple in the west (stairs on -Y and +Y, a way in on +X)
OLD, OLD2, MOSS = (.300, .290, .255), (.235, .225, .200), (.125, .190, .060)
def temple():
    if ONLY and 'Temple' not in ONLY: return
    reset(); b, s, l, g = Build(71), Build(72), Build(73), Build(74); rs = b.rs; H, T = 1.25, (9.0, 7.2, 5.4, 3.8); SH = (-.60, .60, 1.05, 2.25)          # SH: a shaft from the top down into the chamber
    def tone(m): k = np.clip(m + .35 * rs.randn(), 0, 1) * .75; c = np.array(OLD if rs.rand() < .6 else OLD2); return c * (1 - k) + np.array(MOSS) * k
    def slab(x0, x1, y0, y1, z0, z1): b.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), np.array(OLD2) * .8, bev=.004, a=.02)
    for k in (0, 1):                                              # solid but for the way in and the chamber
        h, z0, z1 = T[k], k * H, (k + 1) * H; slab(-h, -2.6, -h, h, z0, z1); slab(-2.6, h, 2.6, h, z0, z1); slab(-2.6, h, -h, -2.6, z0, z1); slab(2.6, h, .80, 2.6, z0, z1); slab(2.6, h, -2.6, -.80, z0, z1)
    x0, x1, y0, y1 = SH; slab(-2.6, x0, -2.6, 2.6, 2.28, 2.5); slab(x1, 7.2, -2.6, 2.6, 2.28, 2.5); slab(x0, x1, -2.6, y0, 2.28, 2.5); slab(x0, x1, y1, 2.6, 2.28, 2.5)
    for k in (2, 3): h, z0, z1 = T[k], k * H, (k + 1) * H; slab(-h, x0, -h, h, z0, z1); slab(x1, h, -h, h, z0, z1); slab(x0, x1, -h, y0, z0, z1); slab(x0, x1, y1, h, z0, z1)
    def course(p, d, n, L, z, h, moss, skip=()):                  # a row of cut blocks along a face
        x = -L; ang = math.degrees(math.atan2(d[1], d[0]))
        while x < L - .05:
            w = min(L - x, .55 + .75 * rs.rand()); w = L - x if L - x - w < .35 else w; m = x + w / 2; x += w
            if any(a < m + w * .5 and m - w * .5 < e for a, e in skip) : 
                if any(a <= m <= e for a, e in skip): continue
            out_ = .05 + .05 * rs.rand() - (.12 if rs.rand() < .05 else 0); q = np.array(p) + np.array(d) * m + np.array(n) * out_ + (0, 0, z + h / 2); b.box(q, (w / 2 - .010, .13, h / 2 - .008), tone(moss), R(0, 0, ang + rs.randn() * .5), bev=.035, a=.14)
    for k, h in enumerate(T):
        for j in range(3):
            z = k * H + j * H / 3; m = .10 + .18 * j + (.20 if k == 0 and j == 0 else 0)
            for (dx, dy), (nx, ny) in (((1, 0), (0, -1)), ((1, 0), (0, 1)), ((0, 1), (1, 0)), ((0, 1), (-1, 0))):
                skip = [(-1.42, 1.42)] if ny else [(-.95, .95)] if nx > 0 and k < 2 else []; course((nx * h, ny * h, 0), (dx, dy, 0), (nx, ny, 0), h + .06, z, H / 3, m, skip)
        n = int(h * 2 / .9); zt = (k + 1) * H                       # paving on the ledges, softly uneven
        for i in range(n):
            for j in range(n):
                x, y = -h + (i + .5) * 2 * h / n, -h + (j + .5) * 2 * h / n; inner = T[k + 1] - .5 if k < 3 else -1
                if max(abs(x), abs(y)) < inner or abs(x) < 1.6 and abs(y) > inner and k < 3 or (k == 0 and x > 0 and abs(y) < 1.25) or (k == 3 and x0 - .42 < x < x1 + .42 and y0 - .42 < y < y1 + .42): continue
                b.box((x, y, zt + .004), (h / n - .012, h / n - .012, .030 + .014 * rs.rand()), tone(.40), bev=.02, a=.16)
    for sg in (-1, 1):                                            # the big stairs, flanked by walls with fire bowls
        n, run, rise = 27, .27, 5.0 / 27
        for i in range(n):
            y = sg * (3.8 + run * (n - i - .5)); z = rise * (i + 1); x = -1.25
            while x < 1.2: w = min(1.25 - x, .6 + .5 * rs.rand()); w = 1.25 - x if 1.25 - x - w < .35 else w; b.box((x + w / 2, y, z - rise * .9), (w / 2 - .006, run * .56, rise * .9), tone(.28), bev=.018, a=.12); x += w
        for sx in (-1, 1):
            m = 9
            for i in range(m):                                    # stepped side walls
                yy = sg * (3.8 + run * n * (1 - (i + .5) / m)); top = 5.0 * (i + 1) / m + .28; b.box((sx * 1.52, yy, top / 2 - .1), (.24, run * n / m / 2 + .005, top / 2 + .1), tone(.22), bev=.03, a=.12); b.box((sx * 1.52, yy, top + .04), (.29, run * n / m / 2 + .02, .055), tone(.36), bev=.025)
            f = (sx * 1.52, sg * (3.8 + run * n + .36), 0); b.box((f[0], f[1], .45), (.36, .36, .55), tone(.2), bev=.05); b.box((f[0], f[1], 1.05), (.42, .42, .07), tone(.3), bev=.03); s.lathe([(0, 1.12), (.16, 1.12), (.20, 1.20), (.38, 1.42), (.40, 1.50), (.34, 1.50), (.28, 1.40), (0, 1.36)], (f[0], f[1], 0), OLD2, seg=16)
            [s.blob((f[0] + .16 * math.cos(q), f[1] + .16 * math.sin(q), 1.44), (.10, .10, .08), (.09, .06, .05), sub=1, seed=int(q * 9)) for q in (0, 2, 4)]; g.lathe([(0, 1.42), (.14, 1.45), (.17, 1.56), (.10, 1.74), (.03, 1.92), (0, 1.98)], (f[0], f[1], 0), GLOW, seg=9, a=0)
    # the way in: cheeks, lintel, lined passage, chamber
    for sy in (-1, 1):
        b.box((7.32, sy * 1.0, 1.10), (.24, .22, 1.12), tone(.15), bev=.04)
        for i in range(8):
            for j in range(5): b.box((2.9 + i * .58, sy * .82, .22 + j * .44), (.28, .05, .212), tone(.05), bev=.02, a=.16)
        for i in range(4):
            for j in range(3): b.box((7.75 + i * .42, sy * .82, .21 + j * .41), (.20, .05, .20), tone(.35), bev=.02, a=.16)
    b.box((7.34, 0, 2.38), (.30, 1.45, .20), tone(.2), bev=.05); s.blob((7.62, 0, 2.42), (.14, .30, .24), OLD, sub=2, amp=.05, seed=3); [s.blob((7.70, y, 2.50), (.05, .05, .05), (.05, .05, .05), sub=1, amp=0) for y in (-.11, .11)]; [s.blob((7.60, y, 2.46), (.05, .10, .12), OLD2, sub=1, amp=.04) for y in (-.33, .33)]
    for i in range(12):
        for j in range(4):
            x, y = 2.6 + (i + .5) * .55, -.8 + (j + .5) * .4; b.box((x, y, .02), (.268, .192, .05), tone(.18), bev=.015, a=.18)
    for i in range(8):
        for j in range(8): b.box((-2.6 + (i + .5) * .65, -2.6 + (j + .5) * .65, .02), (.318, .318, .05), tone(.06), bev=.018, a=.2)
    for (dx, dy), (nx, ny) in (((1, 0), (0, -1)), ((1, 0), (0, 1)), ((0, 1), (1, 0)), ((0, 1), (-1, 0))):
        for j in range(5): course((nx * 2.72, ny * 2.72, 0), (dx, dy, 0), (-nx, -ny, 0), 2.6, .02 + j * .45, .45, .02, [(-.80, .80)] if nx > 0 else [])
    for x, y in ((-1.9, -1.9), (1.9, -1.9), (-1.9, 1.9), (1.9, 1.9)): s.lathe([(.26, .05), (.26, .20), (.18, .26), (.165, 1.9), (.24, 1.98), (.26, 2.10), (.26, 2.28)], (x, y, 0), OLD, seg=12)
    b.box((-1.55, 0, .38), (.42, .80, .33), tone(0), bev=.04); b.box((-1.55, 0, .75), (.50, .90, .05), tone(0), bev=.02)
    for y in (-.62, .62): s.lathe([(0, .80), (.05, .80), (.045, .96), (0, .97)], (-1.55, y, 0), (.80, .72, .55), seg=8); g.lathe([(0, .97), (.018, .99), (.012, 1.04), (0, 1.08)], (-1.55, y, 0), GLOW, seg=6, a=0)
    for y in np.linspace(-2.2, 2.2, 4): 
        if abs(y) > .3: s.blob((-2.55, y, 1.5), (.08, .16, .18), OLD, sub=1, amp=.08, seed=int(y * 10) + 50)
    # the roof on top, and the Monkey King looking down the stairs
    for x, y in ((-2.7, -2.5), (2.7, -2.5), (-2.7, 2.7), (2.7, 2.7), (-2.7, .1), (2.7, .1)):
        zz = 5.0
        for i in range(6): h = .42; b.box((x, y, zz + h / 2), (.23 - .008 * (i % 2), .23 - .008 * (i % 2), h / 2 - .004), tone(.12), R(0, 0, rs.randn() * 1.5), bev=.03, a=.14); zz += h
        b.box((x, y, zz + .06), (.32, .32, .07), tone(.2), bev=.03)
    zz = 7.66
    for h, t in ((3.35, .22), (2.75, .24), (2.05, .24), (1.3, .24), (.6, .3)):
        m = max(2, int(h * 2 / .8))
        for i in range(m):
            for j in range(m):
                if h > 1 and max(abs(i - (m - 1) / 2), abs(j - (m - 1) / 2)) < (m - 1) / 2 - 1.1 and h < 3: continue
                if h > 3 and rs.rand() < .04: continue
                b.box((-h + (i + .5) * 2 * h / m, .1 - h + (j + .5) * 2 * h / m, zz + t / 2), (h / m - .008, h / m - .008, t / 2), tone(.30), bev=.03, a=.14)
        zz += t
    K = (0, -.55, 5.0); C = np.array((.36, .34, .29)); P = lambda x, y, z: (K[0] + x, K[1] + y, K[2] + z); b.box(P(0, 0, .22), (.72, .62, .25), tone(.15), bev=.05)
    s.blob(P(0, .02, .90), (.44, .38, .48), C, sub=2, amp=.05, seed=1); s.blob(P(0, -.06, 1.62), (.37, .33, .35), C, sub=2, amp=.03, seed=2); s.blob(P(0, -.32, 1.52), (.22, .16, .16), C * 1.1, sub=2, amp=.03, seed=4); [s.blob(P(x * .40, .02, 1.66), (.09, .13, .15), C * .9, sub=1, amp=.03) for x in (-1, 1)]; [s.blob(P(x * .13, -.35, 1.72), (.050, .035, .055), (1.0, .60, .09), sub=1, amp=0) for x in (-1, 1)]
    [s.tube(spline([P(x * .40, 0, 1.18), P(x * .56, -.22, .88), P(x * .36, -.44, .66)], 4), [.14] * 3 + [.12] * 3 + [.10] * 3, C, seg=10) for x in (-1, 1)]; [s.tube(spline([P(x * .22, -.12, .60), P(x * .48, -.48, .72), P(x * .34, -.58, .46)], 4), [.17] * 3 + [.15] * 3 + [.11] * 3, C, seg=10) for x in (-1, 1)]
    for i in range(7): a = i * .9; s.lathe([(0, 0), (.035, .02), (0, .15)], P(math.sin(a) * .27, -.04 + math.cos(a) * .24, 1.90), (1.0, .60, .09), seg=5)
    s.lathe([(.27, 0), (.31, 0), (.31, .07), (.27, .07)], P(0, -.04, 1.86), (1.0, .60, .09), seg=16)
    # fallen blocks and creepers
    for i in range(26):
        a = rs.rand() * 6.28; r = 9.9 + 2.6 * rs.rand(); x, y = math.cos(a) * r, math.sin(a) * r
        if abs(x) < 2.6 or x > 0 and abs(y) < 1.9: continue
        b.box((x, y, .10 + .1 * rs.rand()), (.22 + .25 * rs.rand(), .20 + .15 * rs.rand(), .16 + .08 * rs.rand()), tone(.35), R(rs.randn() * 12, rs.randn() * 12, rs.rand() * 180), bev=.05, a=.16)
    lo, hi = np.array((.030, .115, .030)), np.array((.24, .44, .06))
    for i in range(46):
        k = rs.randint(0, 4); h = T[k]; f = rs.randint(0, 4); t = (rs.rand() * 2 - 1) * h * .96; nx, ny = ((0, -1), (0, 1), (1, 0), (-1, 0))[f]
        if ny and abs(t) < 2.0 or nx > 0 and abs(t) < 1.5 and k < 2: continue
        o = np.array((nx * (h + .16) + (0 if nx else t), ny * (h + .16) + (0 if ny else t), (k + 1) * H + .04)); n = np.array((nx, ny, 0)); ln = .5 + .9 * rs.rand(); V = [o - n * .5, o - n * .1 + (0, 0, .05), o + (rs.randn() * .05 * ny, rs.randn() * .05 * nx, -ln * .5), o + (rs.randn() * .12 * ny, rs.randn() * .12 * nx, -ln)]
        n0 = len(l.V); l.tube(spline(V, 3), .016, (.10, .12, .035), seg=4, cap=False); l.U[n0:] = [(.75, .75)] * (len(l.V) - n0)
        for q in spline(V, 4): x = unit(rs.randn(3) * (1 - abs(n)) + 1e-3) * .13; l.card(np.array(q) + n * .06, x, unit(np.cross(x, n)) * .13, unit(n + (0, 0, .5)), lo + (hi - lo) * rs.rand(), (0, 1))
    for i in range(16): a = i * .39 + .2; k = rs.randint(0, 3); h = (T[k] + T[k + 1]) / 2; x, y = np.clip(math.cos(a) * 1.4, -1, 1) * h, np.clip(math.sin(a) * 1.4, -1, 1) * h; (abs(x) > 2 and not (x > 0 and abs(y) < 1.6)) and l.clump((x, y, (k + 1) * H + .16), (.34, .34, .20), 9, .42, lo, hi)
    done('Temple', [('Solid', b), ('Stone', s), ('Leaves', l), ('Glow', g)], 9, tgt=(0, 0, 3.4), d=(.8, -1, .42), ao=dict(rays=26, reach=1.6), dist=2.9)
temple()

# ================================================================= a house in a giant tree, stairs winding up round the trunk (they start at -Y)
def treehouse():
    if ONLY and 'Treehouse' not in ONLY: return
    reset(); b, k, l, g, d = Build(81), Build(82), Build(83), Build(84), Build(85); rs = b.rs; BARK, BARK2 = np.array((.155, .085, .045)), np.array((.24, .145, .080)); Z = 6.2; N = 33; A0 = math.radians(-90); DA = math.radians(10.9); RISE = Z / N
    zs = np.linspace(-.6, 15.5, 30); rad = lambda z: 1.02 * (1 - .52 * np.clip(z / 15.5, 0, 1)) + .75 * np.exp(-np.clip(z, 0, None) / .55); mid = lambda z: np.array((.25 * math.sin(max(z - 6, 0) * .16), .2 * math.sin(max(z - 6, 0) * .2), z)); T = [mid(z) for z in zs]
    k.tube(T, [rad(z) for z in zs], [BARK * (1 - t) + BARK2 * t for t in np.clip(zs / 15 + .1 * rs.randn(30), 0, 1)], seg=26, flute=.055, cap=False, uv=5, noise=.03)
    for i in range(8):
        a = i * .785 + .25; 
        if abs((a - 4.712 + math.pi) % (2 * math.pi) - math.pi) < .55: continue
        q = np.array((math.cos(a), math.sin(a), 0)); L = 2.5 + rs.rand() * .9; k.tube(spline([q * .6 + (0, 0, 1.3), q * 1.45 + (0, 0, .45), q * L + (0, 0, -.2)], 5), list(np.linspace(.34, .10, 11)), BARK * .95, seg=9, cap=False)
    pol = lambda a, r, z: np.array((math.cos(a) * r, math.sin(a) * r, z))
    for i in range(N):                                            # solid treads, each on a bracket let into the trunk
        a = A0 + DA * (i + .5); z = RISE * (i + 1); wedge(b, a - DA * .56, a + DA * .56, .86, 2.42, z - .075, z, PLANK if i % 3 else PLANK2, n=2, a=.2); k.tube([pol(a, .8, z - .46), pol(a, 1.45, z - .20), pol(a, 2.25, z - .10)], [.075, .065, .05], LOG2, seg=7, tip=END); b.tube([pol(a, 2.34, z), pol(a, 2.36, z + .92)], .030, LOG2, seg=6, tip=END) if i % 2 == 0 else 0
    k.tube([pol(A0 + DA * (i + .5), 2.36, RISE * (i + 1) + .92) for i in range(N)], .040, LOG, seg=7, tip=END); k.tube([pol(A0 + DA * (i + .5), 2.35, RISE * (i + 1) + .48) for i in range(N)], .022, LOG, seg=6, tip=END)
    end = A0 + DA * N; hole = math.radians(136)                   # the deck: a full outer ring, and an inner ring that leaves the stairwell open
    n = 40
    for i in range(n): a0, a1 = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n; wedge(b, a0 + .004, a1 - .004, 2.50, 4.05, Z - .09, Z, (PLANK, PLANK2, LOG)[i % 3], n=1, a=.2)
    m = 28; span = 2 * math.pi - hole
    for i in range(m): a0 = end + span * i / m; wedge(b, a0 + .004, a0 + span / m - .004, .80, 2.49, Z - .09, Z, (PLANK2, PLANK)[i % 2], n=1, a=.2)
    for i in range(12): a = i * .5236 + .1; k.tube([pol(a, 2.40, Z - .20), pol(a, 4.0, Z - .18)], .085, LOG2, seg=8, tip=END); 0 < (a - end) % (2 * math.pi) < span and k.tube([pol(a, .8, Z - .20), pol(a, 2.45, Z - .20)], .085, LOG2, seg=8, tip=END)
    for i in range(6):                                           # stilts carry the outer ring, so nothing hangs in the way on the stairs
        a = math.radians(-60 + i * 60 + 4); k.tube([pol(a, 3.95, -.5), pol(a, 3.80, 2.6), pol(a, 3.72, Z - .2)], [.15, .125, .11], LOG, seg=9, tip=END); [k.tube([pol(a, 3.76, Z - 1.35), pol(a + w, 3.70, Z - .22)], .06, LOG2, seg=7, tip=END) for w in (-.32, .32)]
    for r in (2.45, 3.7): k.tube([pol(a, r, Z - .17) for a in np.linspace(0, 2 * math.pi, 33)], .075, LOG, seg=7, cap=False)
    def fence(a0, a1, r, cnt):
        A = np.linspace(a0, a1, cnt); [b.tube([pol(a, r, Z), pol(a, r, Z + 1.0)], .042, LOG2, seg=7, tip=END) for a in A]
        for z in (.38, .70, .98): k.tube([pol(a, r + .01 * math.sin(a * 7 + z * 9), Z + z) for a in A], .034 if z > .9 else .022, LOG, seg=6, tip=END)
    fence(end - hole + .10, end - .30, 2.52, 7); fence(math.radians(20), math.radians(20 + 340), 3.96, 34)
    for i in range(8): a = i * .785 + .39; k.tube([pol(a, 3.72, Z), pol(a, 3.72, Z + 2.25)], .075, LOG2, seg=8, tip=END)          # posts and a shingled roof round the trunk
    k.tube([pol(a, 3.72, Z + 2.25) for a in np.linspace(0, 2 * math.pi, 33)], .08, LOG, seg=7, cap=False)
    for j in range(9):
        r1 = 4.55 - j * .43; r0 = r1 - .62; z = Z + 1.98 + j * .235; c = max(10, int(r1 * 6.6)); off = (j % 2) * .5
        for i in range(c):
            a = (i + off) * 2 * math.pi / c; Q = R(0, 0, math.degrees(a)) @ R(0, 29, 0); b.box(pol(a, (r0 + r1) / 2, z + .07 + .02 * rs.rand()), (.36, math.pi * r1 / c * 1.02, .020), ROOF if rs.rand() < .6 else ROOF2, Q, bev=.006, a=.22)
    for i in range(14):                                          # a half wall of planks on the windy side
        a = math.radians(100 + i * 9.6); 
        if (a - end) % (2 * math.pi) > span: pass
        b.box(pol(a, 3.70, Z + .62), (.028, .30, .60), PLANK2 if i % 2 else PLANK, R(0, 0, math.degrees(a)), bev=.01, a=.2)
    def sit(at_, r, z, h, c): b.box(pol(at_, r, z), h, c, R(0, 0, math.degrees(at_)), a=.1)
    ta = math.radians(152); sit(ta, 2.95, Z + .72, (.42, .62, .03), PLANK); [b.tube([pol(ta, 2.95, 0) + R(0, 0, math.degrees(ta)) @ np.array((x * .34, y * .52, Z)), pol(ta, 2.95, 0) + R(0, 0, math.degrees(ta)) @ np.array((x * .34, y * .52, Z + .70))], .03, LOG2, seg=6, tip=END) for x in (-1, 1) for y in (-1, 1)]
    d.box(pol(ta, 2.90, Z + .756), (.20, .28, .004), CREAM, R(0, 0, 141), bev=.001); lantern(b, g, pol(ta, 2.95, 0) + (.16, .34, Z + .93)); ra = math.radians(215)
    for i in range(9): f = i / 8 - .5; d.box(pol(ra, 2.95, Z + .012) + R(0, 0, 215) @ np.array((0, f * 1.7, 0)), (.62, .100, .010), RED if i % 2 else CREAM, R(0, 0, 215), bev=.003)             # a rug
    for a in (math.radians(60), math.radians(238), math.radians(-28)): lantern(b, g, pol(a, 3.4, Z + 1.92)); k.tube([pol(a, 3.4, Z + 2.09), pol(a, 3.4, Z + 2.45)], .012, IRON, seg=5)
    lantern(b, g, pol(A0 - .55, 2.7, 2.0)); k.tube([pol(A0 - .55, 2.7, -.2), pol(A0 - .55, 2.7, 2.3), pol(A0 - .55, 2.45, 2.34)], [.06, .05, .03], LOG2, seg=8, tip=END)
    for a in (math.radians(20), math.radians(95), math.radians(305)):  # bunting
        P0, P1 = pol(a, 3.72, Z + 2.15), pol(a + .785, 3.72, Z + 2.15); S_ = [P0 + (P1 - P0) * t - np.array((0, 0, .30 * 4 * t * (1 - t))) for t in np.linspace(0, 1, 9)]; k.tube(S_, .008, CREAM, seg=4)
        for i in range(8): p = (S_[i] + S_[i + 1]) / 2; e = unit(S_[i + 1] - S_[i]) * .10; nn = unit(np.cross(e, (0, 0, 1))); [d.add([p - e, p + e, p - (0, 0, .22)], [nn * q] * 3, [(RED, CREAM, CLOTH, BRASS)[i % 4]] * 3, [(0, 0)] * 3, [(0, 1, 2)]) for q in (-1, 1)]
    lo, hi = np.array((.028, .110, .032)), np.array((.24, .44, .060)); top = mid(15.2)      # the crown
    for i in range(9):
        a = i * 2.4 + .4; h = 9.6 + i * .62; L = 5.4 - i * .28; q = np.array((math.cos(a), math.sin(a), 0)); p = mid(h); P = spline([p, p + q * L * .4 + (0, 0, .5), p + q * L * .75 + (0, 0, 1.1), p + q * L + (0, 0, 1.5)], 4); k.tube(P, list(np.linspace(.30, .07, len(P))), BARK2, seg=8, cap=False); l.clump(P[-1] + (0, 0, .4), (1.9, 1.9, 1.1), 62, 1.35, lo, hi, centre=top - (0, 0, 3)); l.clump(P[len(P) // 2] + np.array((-q[1], q[0], 0)) * 1.2 + (0, 0, .7), (1.3, 1.3, .8), 34, 1.2, lo, hi, centre=top - (0, 0, 3))
    for x, y, z, r in ((0, 0, 1.6, 3.0), (2.2, .8, .6, 2.3), (-1.9, 1.5, .7, 2.3), (.2, -2.4, .6, 2.3)): l.clump(top + (x, y, z), (r, r, r * .65), int(r * 38), 1.5, lo, hi, centre=top - (0, 0, 2.5))
    for i in range(12): a = i * 1.7; p = mid(10.5 + i * .3) + pol(a, 2.2 + (i % 4) * .7, 0) + (0, 0, .5); ln = 1.6 + 2.2 * rs.rand(); n0 = len(l.V); vp = [p - (0, 0, j * ln / 5) + rs.randn(3) * .04 for j in range(6)]; l.tube(vp, .016, (.07, .15, .03), seg=4, cap=False); l.U[n0:] = [(.75, .75)] * (len(l.V) - n0); [l.card(q + x * .8, x, unit(np.cross(x, (0, 1, .3))) * .12, unit(x + (0, 0, .5)), hi, (0, 1)) for q in vp[1:] for x in (unit(rs.randn(3)) * .12, unit(rs.randn(3)) * .12)]
    b.V += d.V; o = len(b.N); b.F += [tuple(i + o for i in f) for f in d.F]; b.N += d.N; b.C += d.C; b.U += d.U
    done('Treehouse', [('Solid', b), ('Bark', k), ('Leaves', l), ('Glow', g)], 14, tgt=(0, 0, 6.6), d=(.55, -1, .20), ao=dict(rays=22, reach=1.4), dist=1.9)
treehouse()

print('ALL DONE')
