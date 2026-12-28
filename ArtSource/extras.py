"""Furniture to search, things that fill the rooms, the Monkey King's shrine, bananas and island toys. Set ONLY=Name,Name to rebuild some.

Moving parts are separate objects (Lid, Drawer, DoorL ...) modelled where they rest; PrefabSetup.cs knows the points they turn about.
Usage: blender -b -P extras.py -- <Art/Models/Extras> [preview prefix]
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from wg_env import *
from wg_sdf import Sculpt, rot
out = sys.argv[sys.argv.index('--') + 1]; prev = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else None; os.makedirs(out, exist_ok=True)
LOG, LOG2, END = (.27, .135, .060), (.33, .175, .080), (.50, .32, .16); PLANK, PLANK2, DARK = (.36, .205, .105), (.29, .155, .075), (.10, .055, .035); OAK, TEAL, WALN = (.46, .27, .13), (.10, .30, .31), (.20, .095, .045)
ROOF2 = (.12, .26, .20); STONE = (.33, .31, .29); IRON, BRASS, GLASS = (.045, .05, .06), (.62, .36, .085), (.55, .78, .85); RED, CREAM, CLOTH = (.62, .075, .055), (.80, .70, .52), (.20, .32, .42)
GLOW = (3.2, 1.7, .55); YEL, TIP, GOLD = (.93, .62, .045), (.12, .065, .02), (1.0, .60, .09); X, Y, Z = 0, 1, 2
ONLY = [n for n in os.environ.get('ONLY', '').split(',') if n]

def done(name, parts, h, tgt=None, d=(.7, -1, .45), dist=2.6, **ao):
    obs = [b.obj(n, **{**dict(rays=28, reach=min(1.2, h * .6)), **ao}) if isinstance(b, Build) else b for n, b in parts if not isinstance(b, Build) or b.V]; export(f'{out}/{name}.fbx', obs); tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs); print('MADE', name, tris)
    if prev:
        m = bpy.data.materials.new('v'); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; nt.links.new(at.outputs[0], mx.inputs[0]); nt.links.new(at.outputs[1], next(i for i in mx.inputs if i.name == 'Scale')); nt.links.new(mx.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .6
        for o in obs: o.data.materials.clear(); o.data.materials.append(m)
        shoot(f'{prev}_{name}', tgt or (0, 0, h * .45), h * dist, [d], size=(400, 360), lens=50, samples=14)
def make(name, h, **k):
    def go(fn):
        if ONLY and name not in ONLY: return
        reset(); parts = {n: Build(100 + i) for i, n in enumerate(('Solid', 'Glow', 'Lid', 'Drawer', 'DoorL', 'DoorR', 'Leaves', 'Metal'))}; fn(parts); done(name, list(parts.items()), h, **k)
    return go
class P(dict): pass
def legs(b, x, y, h, w=.03, c=WALN): [b.box((sx * x, sy * y, h / 2), (w, w, h / 2), c, bev=.008) for sx in (-1, 1) for sy in (-1, 1)]
def knob(b, p, r=.017): b.lathe([(r * .5, 0), (r * .5, r * .8), (r, r * 1.2), (r * .9, r * 2.1), (0, r * 2.4)], p, BRASS, seg=10, rot=R(90))
def sculpted(s, name, cell, tris, paint):
    """A smooth body from blended shapes, coloured by paint(point, normal)."""
    ob = s.mesh(name, cell, tris); me = ob.data; at = me.color_attributes.get('Col') or me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); N = me.vertices
    for l in me.loops: v = N[l.vertex_index]; a = at.data[l.index].color[3]; c = paint(np.array(v.co), np.array(v.normal)); at.data[l.index].color = (*c, a)
    if not me.uv_layers: me.uv_layers.new(name='UV')
    return ob

# ================================================================= things to search (front faces -Y, back at +Y)
@make('Drawers', .95)
def _(p):
    b, d = p['Solid'], p['Drawer']; W, D, H = .50, .24, .86
    b.box((0, 0, H), (W + .03, D + .03, .022), OAK, bev=.012); b.box((0, D - .015, H / 2 + .03), (W, .015, H / 2 - .05), PLANK2); [b.box((s * (W - .02), 0, H / 2 + .03), (.02, D, H / 2 - .05), OAK) for s in (-1, 1)]; b.box((0, 0, .08), (W, D, .018), PLANK2); legs(b, W - .03, D - .03, .10)
    for i, z in enumerate((.24, .48)): b.box((0, -D - .006, z), (W - .045, .012, .105), OAK, bev=.008); b.box((0, -D - .012, z), (W - .11, .010, .066), (.52, .31, .15), bev=.008); [knob(b, (x, -D - .02, z)) for x in (-.24, .24)]
    b.box((0, 0, .60), (W - .04, D - .02, .008), DARK); z = .715; d.box((0, -D - .006, z), (W - .045, .012, .095), OAK, bev=.008); d.box((0, -D - .012, z), (W - .11, .010, .058), (.52, .31, .15), bev=.008); [knob(d, (x, -D - .02, z)) for x in (-.24, .24)]
    d.box((0, 0, z - .075), (W - .06, D - .03, .008), PLANK); [d.box((s * (W - .065), 0, z - .01), (.008, D - .03, .062), PLANK) for s in (-1, 1)]; d.box((0, D - .04, z - .01), (W - .06, .008, .062), PLANK); d.box((.18, .02, z - .06), (.14, .10, .012), CREAM, R(0, 0, 9), bev=.003); d.box((-.22, .03, z - .055), (.09, .07, .02), RED, R(0, 0, -14), bev=.004)
@make('Cupboard', 1.8)
def _(p):
    b = p['Solid']; W, D, H = .52, .23, 1.74
    b.box((0, -.01, H), (W + .04, D + .04, .03), TEAL, bev=.014); b.box((0, -.02, H + .045), (W + .01, D + .02, .02), TEAL, bev=.01); b.box((0, D - .012, H / 2 + .04), (W, .012, H / 2 - .06), PLANK2); [b.box((s * (W - .018), 0, H / 2 + .04), (.018, D, H / 2 - .06), TEAL) for s in (-1, 1)]; b.box((0, 0, .07), (W, D, .03), TEAL, bev=.01); legs(b, W - .03, D - .03, .08)
    [b.box((0, .01, z), (W - .03, D - .03, .012), PLANK) for z in (.55, .98, 1.38)]
    for i in range(5): b.lathe([(0, 0), (.045, 0), (.05, .09), (.032, .12), (.032, .135), (0, .135)], (-.36 + i * .17, .08, 1.392), [CLOTH, CREAM, RED, BRASS, ROOF2][i], seg=12)
    for i in range(3): b.lathe([(0, 0), (.085, .008), (.10, .022), (.092, .024), (0, .012)], (-.28, .06, .992 + i * .018), CREAM, seg=18)
    for i in range(3): b.lathe([(0, 0), (.036, 0), (.040, .085), (.034, .085), (.030, .012), (0, .012)], (.02 + i * .13, .05, .992), [RED, CREAM, CLOTH][i], seg=14); b.tube([(.02 + i * .13 + .038, .05, 1.06), (.02 + i * .13 + .066, .05, 1.045), (.02 + i * .13 + .038, .05, 1.01)], .006, [RED, CREAM, CLOTH][i], seg=5)
    b.blob((-.22, .03, .66), (.15, .13, .11), (.55, .42, .26), sub=2, seed=4); b.tube([(-.22, .03, .75), (-.22, .03, .80)], .035, (.55, .42, .26), seg=8)
    for s, n in ((-1, 'DoorL'), (1, 'DoorR')):
        q = p[n]; x = s * (W / 2 - .004); q.box((x, -D - .010, H / 2 + .05), (W / 2 - .012, .012, H / 2 - .09), TEAL, bev=.006); [q.box((x, -D - .020, z), (W / 2 - .075, .008, h), (.13, .36, .37), bev=.008) for z, h in ((.50, .33), (1.28, .36))]; knob(q, (s * .045, -D - .022, .92)); [q.box((s * (W - .012), -D - .018, z), (.010, .012, .05), BRASS, bev=.003) for z in (.30, 1.50)]
@make('Chest', .62)
def _(p):
    b, l = p['Solid'], p['Lid']; W, D, H = .42, .26, .34
    for z in (.075, .185, .29): [b.box((0, s * D, z), (W, .018, .052), PLANK, bev=.008, a=.18) for s in (-1, 1)]; [b.box((s * W, 0, z), (.018, D, .052), PLANK, bev=.008, a=.18) for s in (-1, 1)]
    b.box((0, 0, .03), (W - .01, D - .01, .012), DARK); [b.box((sx * W, sy * D, H / 2), (.036, .036, H / 2), IRON, bev=.008) for sx in (-1, 1) for sy in (-1, 1)]; b.box((0, 0, .10), (W - .03, D - .03, .035), (.55, .42, .26), bev=.03)
    [b.box((x, -D - .02, H / 2), (.028, .008, H / 2 - .01), IRON, bev=.004) for x in (-.22, .22)]; b.box((0, -D - .024, H - .055), (.055, .012, .055), BRASS, bev=.008); b.box((0, -D - .037, H - .065), (.008, .003, .016), DARK, bev=.001); [b.tube([(s * (W + .02), -.07, .22), (s * (W + .07), -.05, .19), (s * (W + .07), .05, .19), (s * (W + .02), .07, .22)], .012, IRON, seg=6) for s in (-1, 1)]
    T = np.linspace(0, math.pi, 9)
    for a, c in zip(T, T[1:]): m = (a + c) / 2; l.box((0, -math.cos(m) * D, H + .012 + math.sin(m) * .15), (W + .01, math.hypot((math.cos(a) - math.cos(c)) * D, (math.sin(a) - math.sin(c)) * .15) / 2 + .002, .014), PLANK, R(math.degrees(math.atan2((math.sin(c) - math.sin(a)) * .15, -(math.cos(c) - math.cos(a)) * D))), bev=.006, a=.16)
    for x in (-W, -.22, .22, W): l.tube([(x, -math.cos(a) * (D + .012), H + .012 + math.sin(a) * .164) for a in T], .016, IRON, seg=6)
    for s in (-1, 1): V = [(s * (W - .01), -math.cos(a) * D, H + .012 + math.sin(a) * .15) for a in T]; l.add(V, [(s, 0, 0)] * len(V), [PLANK2] * len(V), [(0, 0)] * len(V), [tuple(range(len(V)))])
    l.box((0, -D - .024, H + .03), (.035, .010, .05), BRASS, bev=.006)
@make('LongCrate', .5)
def _(p):
    """Army crate for one rifle: rope handles, steel corners, straw. The lid turns on its back edge."""
    b, l = p['Solid'], p['Lid']; W, D, H = .70, .22, .30; OLIVE, OL2, STENCIL = (.150, .175, .085), (.120, .145, .070), (.78, .70, .46)
    for z in (.085, .20): [b.box((0, s * D, z), (W, .016, .054), OLIVE, bev=.007, a=.16) for s in (-1, 1)]; [b.box((s * W, 0, z), (.016, D, .054), OLIVE, bev=.007, a=.16) for s in (-1, 1)]
    b.box((0, 0, .035), (W - .01, D - .01, .012), DARK); [b.box((x, s * (D + .020), .145), (.040, .010, .115), OL2, bev=.006) for x in (-.46, .46) for s in (-1, 1)]; [b.box((sx * (W + .003), sy * (D + .003), z), (.030, .030, .022), IRON, bev=.006) for sx in (-1, 1) for sy in (-1, 1) for z in (.045, .235)]; [b.box((x, 0, .012), (.05, D, .014), OL2, bev=.005) for x in (-.5, .5)]
    for s in (-1, 1): b.box((s * (W + .024), 0, .185), (.012, .13, .024), OL2, bev=.006); b.tube(spline([(s * (W + .03), -.09, .185), (s * (W + .075), -.06, .10), (s * (W + .085), 0, .085), (s * (W + .075), .06, .10), (s * (W + .03), .09, .185)], 4), .013, (.52, .42, .26), seg=7)
    [b.tube([(x + b.rs.rand() * .1 - .05, y, .085 + .05 * b.rs.rand()), (x + b.rs.rand() * .24 - .12, y + b.rs.rand() * .16 - .08, .10 + .06 * b.rs.rand())], .0045, (.66, .50, .20), seg=4, a=.25) for x in np.linspace(-.6, .6, 26) for y in (-.12, -.04, .04, .12)]; b.box((0, 0, .07), (W - .03, D - .03, .030), (.50, .37, .15), bev=.02)
    for y in (-.147, 0, .147): l.box((0, y, H - .024), (W + .012, .070, .014), OLIVE, bev=.007, a=.16)
    [l.box((x, 0, H + .002), (.045, D + .010, .014), OL2, bev=.006) for x in (-.46, .46)]; [l.box((sx * W, sy * (D - .012), H - .020), (.030, .026, .022), IRON, bev=.006) for sx in (-1, 1) for sy in (-1, 1)]
    for x in (-.27, .27): b.box((x, -D - .024, .205), (.026, .010, .030), IRON, bev=.004); l.box((x, -D - .026, .262), (.018, .008, .038), BRASS, bev=.004)
    for k, (x, w) in enumerate(((-.16, .10), (.02, .05), (.13, .035))): b.box((x, -D - .0165, .20), (w, .001, .013), STENCIL, bev=.0005, a=.04); b.box((x + .02 * k, -D - .0165, .10), (w * .7, .001, .009), STENCIL, bev=.0005, a=.04)
    [l.box((x, -.03, H - .0085), (.012, .06, .0008), STENCIL, R(0, 0, a), bev=.0004, a=.03) for x, a in ((-.10, 35), (-.02, -35), (.06, 35), (.14, -35))]
# ================================================================= room details
@make('Radio', .4)
def _(p):
    b, g = p['Solid'], p['Glow']; b.box((0, 0, .15), (.23, .10, .14), WALN, bev=.035); b.box((-.07, -.102, .15), (.125, .006, .105), (.72, .60, .38), bev=.004); [b.box((-.07 + k * .026, -.110, .15), (.004, .004, .098), (.42, .30, .16), bev=.001) for k in range(-4, 5)]; g.box((.135, -.103, .205), (.065, .004, .034), (1.7, 1.15, .5), bev=.002, a=0); b.box((.150, -.108, .205), (.003, .003, .03), RED, bev=.001)
    [b.lathe([(.030, 0), (.028, .02), (.012, .024), (0, .024)], (x, -.10, .10), BRASS, seg=14, rot=R(90)) for x in (.10, .175)]; b.tube([(.16, .05, .28), (.30, .07, .62)], .004, BRASS, seg=5); b.lathe([(0, -.008), (.008, 0), (0, .008)], (.30, .07, .62), BRASS, seg=8); [b.box((sx * .17, sy * .06, .008), (.02, .02, .010), DARK, bev=.004) for sx in (-1, 1) for sy in (-1, 1)]; b.tube(spline([(-.10, 0, .28), (-.08, 0, .335), (.08, 0, .335), (.10, 0, .28)], 4), .010, BRASS, seg=6)
@make('Globe', .55)
def _(p):
    b = p['Solid']; b.lathe([(0, 0), (.13, 0), (.13, .025), (.05, .05), (.022, .09), (.022, .15), (0, .16)], (0, 0, 0), WALN, seg=20); c = np.array((0, 0, .34)); Q = R(0, 23, 0); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4); o = bpy.context.object; V = np.array([v.co for v in o.data.vertices]); F = [tuple(f.vertices) for f in o.data.polygons]; bpy.data.objects.remove(o); rs = np.random.RandomState(5); K = rs.randn(6, 3) * 2.1; ph = rs.rand(6) * 6; land = sum(np.sin(V @ k + q) for k, q in zip(K, ph)); C = [((.24, .42, .13) if l > .55 else (.62, .52, .28) if l > .2 else (.055, .26, .42)) if abs(v[2]) < .9 else (.85, .85, .82) for l, v in zip(land, V)]; b.add(c + (V @ Q.T) * .165, V @ Q.T, C, [(0, 0)] * len(V), F)
    b.tube([c + Q @ np.array((math.cos(a) * .185, 0, math.sin(a) * .185)) for a in np.linspace(-1.75, 1.75, 17)], .009, BRASS, seg=6); b.tube([c + Q @ np.array((0, 0, -.20)), c + Q @ np.array((0, 0, .20))], .007, BRASS, seg=6)
@make('TableSet', .34)
def _(p):
    b = p['Solid']; b.lathe([(0, 0), (.07, 0), (.095, .05), (.09, .10), (.055, .135), (.05, .145), (.012, .16), (.018, .18), (0, .185)], (0, 0, 0), TEAL, seg=20); b.tube(spline([(.08, 0, .05), (.14, 0, .08), (.16, 0, .135)], 4), [.020, .018, .015, .013, .012, .011, .010, .010, .009], TEAL, seg=8); b.tube(spline([(-.08, 0, .11), (-.145, 0, .11), (-.14, 0, .045), (-.085, 0, .04)], 4), .009, TEAL, seg=6)
    for x, y, c in ((.24, -.12, CREAM), (-.24, -.14, CREAM)): b.lathe([(0, 0), (.09, .008), (.115, .022), (.108, .025), (0, .012)], (x, y, 0), c, seg=22); b.lathe([(.088, .0135), (.094, .017)], (x, y, 0), RED, seg=22); b.lathe([(0, .012), (.036, .012), (.040, .085), (.034, .085), (.030, .022), (0, .022)], (x + .02, y + .19, -.012), [RED, CLOTH][x > 0], seg=14)
    b.blob((.24, -.12, .045), (.055, .038, .034), (.60, .36, .14), sub=2, seed=2, amp=.05); b.tube(spline([(-.30, -.13, .03), (-.24, -.17, .034), (-.18, -.13, .03)], 5), [.008, .014, .017, .018, .018, .018, .018, .017, .016, .014, .007], YEL, seg=8)
@make('Candle', .3)
def _(p):
    b, g = p['Solid'], p['Glow']; b.lathe([(0, 0), (.06, 0), (.065, .014), (.022, .018), (.024, .05), (0, .05)], (0, 0, 0), BRASS, seg=16); b.lathe([(.017, .05), (.0165, .155), (.013, .162), (0, .158)], (0, 0, 0), CREAM, seg=12); b.tube([(.06, 0, .012), (.092, 0, .024), (.062, 0, .034)], .005, BRASS, seg=5); g.lathe([(0, .163), (.009, .178), (.006, .20), (0, .222)], (0, 0, 0), (4, 2.2, .7), seg=8, a=0)
@make('Chair', .95)
def _(p):
    b = p['Solid']; legs(b, .19, .18, .44, .022, OAK); b.box((0, 0, .45), (.225, .215, .018), OAK, bev=.010); b.box((0, 0, .474), (.19, .18, .014), RED, bev=.012); [b.tube([(s * .19, .19, .44), (s * .20, .235, .92)], .021, OAK, seg=8) for s in (-1, 1)]; [b.box((0, .20 + (z - .5) * .08, z), (.18, .010, .035), OAK, bev=.008) for z in (.62, .74, .87)]; [b.tube([(-.19, y, .20), (.19, y, .20)], .012, OAK, seg=6) for y in (-.18, .18)]
@make('Books', .3)
def _(p):
    b = p['Solid']; z = 0
    for i, (c, w, d, t) in enumerate(((RED, .13, .10, .022), (CLOTH, .125, .095, .018), (ROOF2, .12, .085, .026), (BRASS, .10, .08, .016))): Q = R(0, 0, (-9, 14, -3, 22)[i]); b.box((0, 0, z + t), (w, d, t), c, Q, bev=.004); b.box(Q @ np.array((.006, -.004, 0)) + (0, 0, z + t), (w - .002, d + .0005, t - .005), CREAM, Q, bev=.002); z += t * 2
@make('Pictures', .7, ground=False)
def _(p):
    b = p['Solid']                                                    # hangs on a wall behind it (+Y); a map and two portraits
    b.box((0, 0, 0), (.36, .014, .25), WALN, bev=.008); b.box((0, -.014, 0), (.325, .004, .215), (.68, .55, .34), bev=.002); rs = np.random.RandomState(3)
    pts = [(math.cos(a) * (.16 + .03 * math.sin(3 * a + 1) + .02 * math.sin(5 * a)), math.sin(a) * (.13 + .02 * math.sin(2 * a))) for a in np.linspace(0, 2 * math.pi, 40)][:-1]; b.add([(x, -.0195, z) for x, z in pts], [(0, -1, 0)] * len(pts), [(.30, .40, .16)] * len(pts), [(0, 0)] * len(pts), [tuple(range(len(pts)))]); b.tube([(x, -.020, z) for x, z in pts + pts[:1]], .003, DARK, seg=4, cap=False)
    [b.box((x, -.022, z), (.010, .002, .010), RED, R(0, 45, 0), bev=.001) for x, z in ((-.07, .03), (.08, .05), (.07, -.06), (-.05, -.07), (-.02, .10))]; [b.box((.02 + k * .016, -.022, -.02 + .012 * math.sin(k)), (.004, .0015, .002), RED, bev=.0005) for k in range(6)]
    for x, z, fur, face in ((.56, .06, (.20, .42, .55), CREAM), (-.56, -.03, (.55, .20, .06), CREAM)):
        b.box((x, 0, z), (.13, .014, .165), BRASS, bev=.010); b.box((x, -.014, z), (.105, .004, .14), (.16, .22, .17), bev=.002); disc = lambda cx, cz, rx, rz, c, y: b.add([(x + cx + math.cos(a) * rx, y, z + cz + math.sin(a) * rz) for a in np.linspace(0, 2 * math.pi, 21)[:-1]], [(0, -1, 0)] * 20, [c] * 20, [(0, 0)] * 20, [tuple(range(20))])
        disc(0, -.10, .075, .04, fur, -.0185); [disc(s * .062, .02, .026, .028, fur, -.0186) for s in (-1, 1)]; disc(0, .02, .062, .062, fur, -.019); disc(0, .0, .042, .040, face, -.0195); [disc(s * .018, .022, .008, .010, DARK, -.020) for s in (-1, 1)]; disc(0, -.016, .020, .006, DARK, -.020)
@make('PotPlant', .8)
def _(p):
    b, l = p['Solid'], p['Leaves']; b.lathe([(0, 0), (.12, 0), (.16, .22), (.18, .225), (.18, .27), (.155, .27), (.15, .24), (0, .24)], (0, 0, 0), (.58, .22, .10), seg=20); l.clump((0, 0, .50), (.26, .26, .24), 22, .34, (.03, .13, .04), (.22, .44, .08), quad=(1, 0))
@make('Coats', .9, ground=False)
def _(p):
    b = p['Solid']; b.box((0, 0, 0), (.46, .016, .05), WALN, bev=.01); [b.tube([(x, -.01, -.01), (x, -.07, -.015), (x, -.085, .02)], .009, BRASS, seg=6) for x in (-.34, -.11, .12, .35)]
    s = np.array((-.34, -.08, -.04)); V = [(-.13, -.12), (.13, -.12), (.17, -.62), (-.17, -.62)]
    for w, z, d in ((.05, -.02, .05), (.13, -.08, .075), (.15, -.25, .08), (.16, -.45, .085), (.17, -.62, .09)): pass
    b.lathe([(.16, -.62), (.15, -.40), (.135, -.16), (.05, -.05), (0, -.03)], s, (.42, .24, .06), seg=14); [b.tube([s + (sx * .11, 0, -.12), s + (sx * .19, -.02, -.34), s + (sx * .18, -.03, -.52)], [.05, .045, .04], (.38, .21, .05), seg=8) for sx in (-1, 1)]; [b.box(s + (0, -.152 - .0 * k, -.22 - k * .10), (.012, .006, .012), BRASS, bev=.003) for k in range(4)]
    b.lathe([(.17, -.035), (.175, -.03), (.10, -.018), (.095, .06), (.06, .085), (0, .08)], (.35, -.085, -.02), (.52, .38, .18), seg=20, rot=R(62)); b.tube(spline([(.12, -.08, .0), (.10, -.09, -.26), (.16, -.085, -.55)], 5), [.02, .035, .04, .045, .045, .045, .045, .045, .045, .045, .04], RED, seg=8)
@make('Tools', .9, ground=False)
def _(p):
    b = p['Solid']; b.box((0, 0, 0), (.55, .014, .34), PLANK2, bev=.006); H = lambda x, z: b.tube([(x, -.01, z), (x, -.045, z), (x, -.05, z + .02)], .005, IRON, seg=5)
    [H(x, .24) for x in (-.42, -.2, .04, .28)]; b.tube([(-.42, -.045, .20), (-.42, -.045, -.12)], .014, OAK, seg=8); b.box((-.42, -.045, .23), (.075, .022, .024), IRON, bev=.006); b.tube([(-.20, -.045, .24), (-.20, -.045, -.05)], .012, IRON, seg=8); b.lathe([(.022, -.012), (.045, -.012), (.045, .012), (.022, .012)], (-.20, -.045, .25), IRON, seg=6, rot=R(90)); b.lathe([(.014, -.010), (.030, -.010), (.030, .010), (.014, .010)], (-.20, -.045, -.07), IRON, seg=6, rot=R(90))
    b.add([(-.02, -.04, .20), (.34, -.04, .10), (.34, -.04, .05), (-.02, -.04, .08)] * 2, [(0, -1, 0)] * 4 + [(0, 1, 0)] * 4, [(.55, .56, .58)] * 8, [(0, 0)] * 8, [(0, 1, 2, 3), (7, 6, 5, 4)]); b.box((-.06, -.04, .14), (.055, .014, .07), OAK, bev=.012)
    for a0 in (0, .5): b.tube([(.30 + math.cos(a) * (.10 - a0 * .03), -.04 - a0 * .03, -.17 + math.sin(a) * (.10 - a0 * .03)) for a in np.linspace(0, 2 * math.pi, 25)], .016, (.62, .50, .30), seg=7, cap=False)
    b.box((-.15, -.09, -.31), (.36, .085, .012), PLANK); [b.lathe([(0, 0), (.035, 0), (.035, .09), (0, .09)], (x, -.09, -.30), c, seg=12) for x, c in ((-.40, RED), (-.28, CREAM), (-.16, TEAL), (-.03, BRASS))]
@make('Hammock', 1.1, ground=False)
def _(p):
    b = p['Solid']; n, m = 14, 6; L = 1.35                              # strung along X between two trees; ends at x = +-1.9, z = 0
    V, N, C, F = [], [], [], []
    for sd in (1, -1):
        k0 = len(V)
        for i in range(n + 1):
            for j in range(m + 1): t = i / n * 2 - 1; u = j / m * 2 - 1; w = .42 * (1 - .55 * t ** 4); V.append((t * L, u * w, -.62 + .42 * t * t + .22 * u * u * (1 - t * t * .6))); N.append(unit((-.5 * t, -.6 * u, 1)) * sd); C.append(((.80, .24, .12), (.92, .80, .55), (.12, .42, .45))[(j + (i // 7)) % 3])
        for i in range(n):
            for j in range(m): q = k0 + i * (m + 1) + j; F.append((q, q + 1, q + m + 2, q + m + 1))
    b.add(V, N, C, [(0, 0)] * len(V), F); [b.tube([(s * L, u * .19, -.20 + .22 * u * u * .4), (s * 1.9, 0, 0)], .008, CREAM, seg=4) for s in (-1, 1) for u in np.linspace(-1, 1, 5)]
@make('Washing', 1.6)
def _(p):
    b = p['Solid']; [b.tube([(s * 1.6, 0, -.3), (s * 1.6, 0, 1.75)], .045, LOG2, seg=8, tip=END) for s in (-1, 1)]; z = lambda x: 1.62 - .10 * (1 - (x / 1.6) ** 2); b.tube([(x, 0, z(x)) for x in np.linspace(-1.6, 1.6, 13)], .007, CREAM, seg=4)
    for x, w, h, c in ((-1.0, .22, .55, RED), (-.35, .30, .42, CREAM), (.35, .20, .50, CLOTH), (1.0, .26, .36, (.72, .50, .10))):
        q = [(x - w, 0, z(x - w)), (x + w, 0, z(x + w)), (x + w * .94, .05, z(x) - h), (x - w * .96, -.03, z(x) - h)]; b.add(q + q, [(0, -1, 0)] * 4 + [(0, 1, 0)] * 4, [c] * 8, [(0, 0)] * 8, [(0, 1, 2, 3), (7, 6, 5, 4)]); [b.box((x + s * w * .8, 0, z(x + s * w * .8)), (.010, .012, .032), OAK, bev=.003) for s in (-1, 1)]
# ================================================================= bananas
def banana(b, s=1., c=YEL, o=(0, 0, 0), q=np.eye(3), tipc=TIP, seg=9):
    P0 = [np.array((math.sin(a) * .115 - .0, 0, .115 - math.cos(a) * .115)) for a in np.linspace(-.95, .95, 11)]; r = [.007, .016, .021, .0235, .0245, .025, .0245, .023, .020, .014, .006]; cols = [np.array(tipc)] + [np.array(c) * (1.0 + .06 * math.sin(i)) for i in range(9)] + [np.array(tipc)]
    b.tube([np.array(o) + q @ (x * s) for x in P0], [v * s for v in r], cols, seg=seg); e = P0[-1] * s; b.tube([np.array(o) + q @ e, np.array(o) + q @ (e + np.array((.012, 0, .022)) * s)], [.007 * s, .006 * s], np.array(tipc) * 2.4, seg=6)
@make('Banana', .2, d=(.2, -1, .4), dist=3)
def _(p): banana(p['Solid'], seg=12)
@make('GoldenBanana', .3, d=(.2, -1, .4), dist=3)
def _(p): banana(p['Metal'], 1.55, GOLD, tipc=(.75, .36, .05), seg=16)
@make('BananaHand', .3, d=(.4, -1, .4), dist=3)
def _(p):
    b = p['Solid']
    for i, a in enumerate((-50, -22, 6, 34)): banana(b, .95 + .05 * (i % 2), YEL, (0, 0, .03), R(0, 0, a) @ R(-24 - 4 * i) @ R(0, 0, 90))
DUNG, DUNG2 = (.20, .105, .040), (.31, .175, .075)
@make('Dung', .12, d=(.4, -1, .5), dist=3)
def _(p):                                             # a soft swirl that sits in a palm: the origin is its underside
    b = p['Solid']; T = np.linspace(0, 1, 34); a = T * 2 * math.pi * 2.7; r = .036 * (1 - T) ** .8; z = .014 + .058 * T ** .95; P0 = [np.array((math.cos(q) * k, math.sin(q) * k, h)) for q, k, h in zip(a, r, z)]
    b.tube(P0, [.0165 * (1 - .72 * t ** 1.6) * (1 + .07 * math.sin(i * 2.3)) for i, t in enumerate(T)], [np.array(DUNG) * (1 - k) + np.array(DUNG2) * k for k in (.5 + .5 * np.sin(np.arange(34) * 1.7))], seg=9)
    for q, h in ((.6, .030), (2.9, .022), (4.6, .040)): b.tube([(math.cos(q) * .040, math.sin(q) * .040, h), (math.cos(q) * .052, math.sin(q) * .052, h + .006)], [.004, .003], (.66, .52, .22), seg=5)
@make('Smear', .3, d=(.4, -1, 1), dist=3)
def _(p):                                             # where it landed
    b = p['Solid']; rs = np.random.RandomState(5); N = 26; A = np.arange(N) * 2 * math.pi / N; R0 = .105 * (1 + .30 * np.sin(A * 3 + 1) + .20 * np.sin(A * 7)) ; V = [(0, 0, .030)] + [(math.cos(t) * r * .6, math.sin(t) * r * .6, .024) for t, r in zip(A, R0)] + [(math.cos(t) * r, math.sin(t) * r, .001) for t, r in zip(A, R0)]
    n = [(0, 0, 1)] * (1 + N) + [unit((math.cos(t), math.sin(t), .8)) for t in A]; c = [DUNG2] + [DUNG2 if i % 3 else DUNG for i in range(N)] + [DUNG] * N; F = [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)] + [(1 + i, 1 + N + i, 1 + N + (i + 1) % N, 1 + (i + 1) % N) for i in range(N)]; b.add(V, n, c, [(0, 0)] * len(V), F)
    for i in range(9): t, d, r = rs.rand() * 6.28, .15 + .11 * rs.rand(), .010 + .014 * rs.rand(); b.lathe([(0, .010), (r * .7, .008), (r, .001)], (math.cos(t) * d, math.sin(t) * d, 0), DUNG, seg=8)
@make('Peel', .16, d=(.4, -1, .7), dist=3.4)
def _(p):
    b = p['Solid']
    for i in range(4):
        a = i * math.pi / 2 + .3 * (i % 2); d = np.array((math.cos(a), math.sin(a), 0)); s = np.array((-d[1], d[0], 0)); T = np.linspace(0, 1, 7); V, N, C, F = [], [], [], []
        for sd in (1, -1):
            k = len(V)
            for t in T: w = .026 * (1 - t ** 3 * .8); pz = .075 * (1 - t) ** 1.6 + .008 + .012 * math.sin(t * 5 + i); c = d * (.012 + .135 * t) + (0, 0, pz); [V.append(c + s * w * u + (0, 0, -.006 * abs(u))) or N.append(unit(d * (1 - t) * .8 + (0, 0, .6 + t)) * sd) or C.append(YEL if sd > 0 else (.92, .84, .58)) for u in (-1, 0, 1)]
            for j in range(6):
                for u in range(2): q = k + j * 3 + u; F.append((q, q + 1, q + 4, q + 3))
        b.add(V, N, C, [(0, 0)] * len(V), F)
    b.tube([(0, 0, .072), (.004, 0, .095), (.012, 0, .115)], [.014, .009, .007], TIP, seg=7)
@make('BananaPlant', 3.2, dist=2.2)
def _(p):
    b, l = p['Solid'], p['Leaves']; H = 1.95; T = spline([(0, 0, -.3), (0, 0, .4), (.05, .03, 1.2), (.10, .05, H)], 5); b.tube(T, list(np.linspace(.15, .085, len(T))), [np.array((.34, .36, .12)) * (.8 + .25 * (i % 2)) for i in range(len(T))], seg=11, flute=.05); top = np.array(T[-1]); rs = l.rs
    def leaf(a, L, up, w=.30):
        d = np.array((math.cos(a), math.sin(a), 0)); s = np.array((-d[1], d[0], 0)); n = 9; V, N, C, U, F = [], [], [], [], []
        for i in range(n):
            t = i / (n - 1); c = top + d * L * (t - .10 * t * t) + (0, 0, up * math.sin(t * 2.3) * L * .55 - t ** 2.4 * L * .62); wd = w * math.sin(min(1, t * 1.15 + .06) * math.pi) ** .55 + .02
            for u in (-1, 0, 1): V.append(c + s * u * wd * (1 + .16 * ((i % 2) - .5)) + (0, 0, -abs(u) * .09)); N.append(unit(np.array((0, 0, 1)) + s * u * .5 + d * .2)); C.append(np.array((.13, .36, .055)) * (.8 + .5 * t) if u else np.array((.42, .55, .14))); U.append((.75, .75))
        for i in range(n - 1): [F.append((i * 3 + u, i * 3 + u + 1, i * 3 + u + 4, i * 3 + u + 3)) for u in (0, 1)]
        l.add(V, N, C, U, F); l.add(V, [-x for x in N], [c * .7 for c in C], U, F)
    [leaf(i * 2.4 + .3, 1.35 + .3 * rs.rand(), .9 + .5 * (i % 3) * .5) for i in range(8)]
@make('BananaBunch', .8, ground=False, tgt=(0, 0, -.35))
def _(p):
    b = p['Solid']; b.tube([(0, 0, .05), (0, 0, -.62)], .022, (.30, .34, .10), seg=7)                       # hangs from the plant; hidden while it regrows
    for t in range(4):
        for i in range(8 - t): a = i * 2 * math.pi / (8 - t) + t * .5; banana(b, .82 - .06 * t, (.86, .68, .07) if t < 3 else (.52, .62, .10), np.array((math.cos(a) * .055, math.sin(a) * .055, -.10 - t * .125)), R(0, 0, math.degrees(a)) @ R(0, -62, 0), seg=6)
    b.blob((0, 0, -.69), (.055, .055, .09), (.40, .06, .16), sub=1, seed=3, amp=.05)
# ================================================================= the Monkey King's shrine: steps and statue face -Y
@make('Shrine', 4.6, dist=2.0, tgt=(0, 0, 1.7))
def _(p):
    b, g = p['Solid'], p['Glow']; rs = b.rs; ST, MOSS = (.40, .385, .35), (.13, .24, .06)
    def slab(r, z0, z1, n, off=0):                                  # paving stones in two rings, cut to fit
        for r0, r1, m in ((r * .10, r * .56, n // 2), (r * .575, r, n)):
            for i in range(m):
                a0, a1 = off + i * 2 * math.pi / m + .012 / r0 ** .5 * .5, off + (i + 1) * 2 * math.pi / m - .012 / r0 ** .5 * .5; c = np.array(ST) * (.85 + .3 * rs.rand()); T = np.linspace(a0, a1, 4); q = lambda t, rr, z: (math.cos(t) * rr, math.sin(t) * rr, z)
                for t, u in zip(T, T[1:]):
                    d = np.array((math.cos((t + u) / 2), math.sin((t + u) / 2), 0)); f = lambda V, nn: b.add(V, [nn] * 4, [c] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)]); f([q(t, r0, z1), q(t, r1 - .02, z1), q(u, r1 - .02, z1), q(u, r0, z1)], (0, 0, 1)); f([q(t, r1, z0), q(u, r1, z0), q(u, r1, z1 - .02), q(t, r1, z1 - .02)], d); f([q(t, r1, z1 - .02), q(u, r1, z1 - .02), q(u, r1 - .02, z1), q(t, r1 - .02, z1)], unit(d + (0, 0, 1)))
        b.lathe([(r * .985, z0), (r * .985, z1 - .015), (0, z1 - .015)], (0, 0, 0), np.array(ST) * .45, seg=n * 2)
    b.lathe([(3.5, -1.2), (3.42, .06), (0, .06)], (0, 0, 0), np.array(ST) * .7, seg=40); slab(3.3, .0, .16, 18); slab(2.55, .16, .42, 14, .1); b.box((0, 1.0, .86), (1.05, .85, .46), ST, bev=.05); b.box((0, 1.0, 1.36), (1.18, .98, .06), np.array(ST) * 1.12, bev=.03)
    for k in range(3): b.box((0, -2.62 + k * .30, .05 + k * .13), (.95, .20, .075), np.array(ST) * (1.0 + .08 * k), bev=.02)
    for s in (-1, 1):                                                  # carved bananas on the plinth
        [b.tube([(s * .55 + math.cos(a) * r, .135, .86 + math.sin(a) * r) for a in np.linspace(3.6, 5.8, 8)], [.012, .03, .04, .044, .044, .04, .03, .012], np.array(ST) * 1.25, seg=6) for r in (.22, .32)]
    b.lathe([(.36, .42), (.34, .48), (.16, .56), (.15, .82), (.42, .98), (.50, 1.06), (.50, 1.12), (.42, 1.12), (.33, 1.03), (0, 1.0)], (0, -.75, 0), np.array(ST) * 1.08, seg=26); b.lathe([(.503, 1.075), (.512, 1.09), (.503, 1.105)], (0, -.75, 0), BRASS, seg=26)      # the offering bowl
    s = Sculpt(); c0 = np.array((0, 1.02, 1.42))                         # the king himself, cross-legged, one hand raised
    E = lambda c, r, k=.06, Rm=None, col=(1, 0, 0): s.ell(c0 + c, r, 'x', col, k, Rm); K = lambda a, d, ra, rb, k=.05, col=(1, 0, 0): s.cone(c0 + a, c0 + d, ra, rb, 'x', col, k)
    E((0, .10, .38), (.52, .44, .42)); E((0, .06, .78), (.46, .38, .40), .1); E((0, -.16, .52), (.36, .30, .36), .08, col=(0, 1, 0)); K((0, .04, 1.0), (0, 0, 1.28), .26, .26)
    for sg in (-1, 1):
        K((sg * .34, .02, .22), (sg * .66, -.34, .17), .20, .16); K((sg * .66, -.34, .16), (sg * .10, -.56, .12), .15, .11); E((sg * -.02 + sg * .10, -.62, .11), (.17, .11, .08), .04, col=(0, 0, 1)); E((sg * .44, .05, .98), (.20, .18, .19), .08)
    K((.46, .02, .96), (.74, -.10, .66), .135, .11); K((.74, -.10, .66), (.62, -.40, .42), .11, .09); E((.60, -.45, .40), (.10, .11, .07), .04, col=(0, 0, 1)); K((-.46, .02, .96), (-.76, -.12, .92), .135, .11); K((-.76, -.12, .92), (-.72, -.26, 1.30), .11, .09); E((-.72, -.28, 1.38), (.085, .06, .11), .04, col=(0, 0, 1)); [K((-.72 + o, -.28, 1.44), (-.72 + o * 1.5, -.28, 1.56), .030, .024, .02, (0, 0, 1)) for o in (-.06, 0, .06)]
    E((0, -.02, 1.52), (.36, .33, .34), .05); [E((sg * .36, .02, 1.52), (.11, .06, .13), .03, col=(0, 0, 1)) for sg in (-1, 1)]; [E((sg * .12, -.23, 1.57), (.13, .09, .13), .04, col=(0, 1, 0)) for sg in (-1, 1)]; E((0, -.30, 1.40), (.21, .15, .15), .05, col=(0, 1, 0)); [K((sg * .04, -.33, 1.71), (sg * .22, -.27, 1.68), .045, .035, .03) for sg in (-1, 1)]; [E((sg * .115, -.318, 1.585), (.042, .025, .046), .008, col=(0, 0, 0)) for sg in (-1, 1)]; s.paint(c0 + (0, -.46, 1.355), (.13, .06, .016), (0, 0, 0), soft=.3)
    def tone(q, n):
        m = s.colours(q[None])[0]; base = np.array((.42, .405, .365)) * m[0] + np.array((.50, .475, .42)) * m[1] + np.array((.47, .44, .385)) * m[2] + np.array((.10, .095, .085)) * max(0, 1 - m.sum()); w = np.clip((n[2] - .35) * 1.6, 0, 1) * (.35 + .65 * (math.sin(q[0] * 9 + q[2] * 5) * math.sin(q[1] * 11 + 1) > -.1)); return base * (1 - w * .75) + np.array(MOSS) * w * .75
    p['Statue'] = sculpted(s, 'Statue', .026, 9000, tone)
    m = p['Metal']; z = c0[2] + 1.80; c = (0, 1.0, 0)                                                       # crown and medal
    m.lathe([(.30, z), (.315, z + .02), (.315, z + .09), (.30, z + .11), (.285, z + .11), (.285, z)], c, GOLD, seg=28); [m.lathe([(.040, 0), (.026, .10), (.0, .20)], (math.cos(a) * .298, 1.0 + math.sin(a) * .298, z + .09), GOLD, seg=6) for a in np.arange(8) * math.pi / 4]; [m.lathe([(0, -.03), (.03, 0), (0, .03)], (math.cos(a) * .315, 1.0 + math.sin(a) * .315, z + .055), RED, seg=8) for a in np.arange(8) * math.pi / 4 + .39]; m.lathe([(0, 0), (.09, 0), (.09, .02), (0, .026)], (0, 1.02 - .455, 1.42 + .74), GOLD, seg=18, rot=R(90))
    for i in range(6):                                                 # torch bowls; Unity lights one for every golden banana delivered
        a = math.radians(-90 + (i - 2.5) * 50); a = math.radians((-160, -128, -52 - 180 * 0, -20, 28, 152)[i]); q = np.array((math.cos(a) * 2.85, math.sin(a) * 2.85, 0)); b.box(q + (0, 0, .62), (.15, .15, .50), np.array(ST) * (.9 + .2 * rs.rand()), R(0, 0, math.degrees(a)), bev=.03); b.box(q + (0, 0, 1.14), (.19, .19, .04), ST, R(0, 0, math.degrees(a)), bev=.02); b.lathe([(0, 1.17), (.10, 1.18), (.19, 1.32), (.20, 1.34), (.17, 1.34), (.12, 1.28), (0, 1.26)], q, (.16, .11, .07), seg=18)
    for i, (a, h, lean) in enumerate(((20, 2.5, 3), (58, 1.5, -5), (122, 2.7, 2), (160, .9, 4))):                                                       # broken pillars behind
        a = math.radians(a); q = np.array((math.cos(a) * 3.0, math.sin(a) * 3.0 + .15, 0)); Q = R(lean, lean * .6); z = .1
        while z < h: k = min(.42, h - z); b.lathe([(.23, 0), (.25, .03), (.25, k - .03), (.23, k), (0, k)], q + Q @ np.array((0, 0, z)), np.array(ST) * (.8 + .35 * rs.rand()), seg=12, rot=Q); z += .43
        if h > 2: b.box(q + Q @ np.array((0, 0, h + .10)), (.33, .33, .09), ST, Q, bev=.03)
@make('Gong', 1.9)
def _(p):
    b, m = p['Solid'], p['Metal']; [b.tube([(s * .72, 0, -.2), (s * .70, 0, 1.75)], .06, (.45, .07, .04), seg=9) for s in (-1, 1)]; b.tube(spline([(-1.0, 0, 1.74), (-.6, 0, 1.66), (.6, 0, 1.66), (1.0, 0, 1.74)], 4), .065, (.45, .07, .04), seg=8, tip=GOLD); b.box((0, 0, .12), (.70, .05, .04), (.45, .07, .04), bev=.01); [b.tube([(s * .22, 0, 1.64), (s * .22, 0, 1.40)], .010, CREAM, seg=5) for s in (-1, 1)]; Q = R(90); m.lathe([(0, -.035), (.09, -.035), (.12, -.012), (.38, -.004), (.43, .012), (.44, .06), (.425, .06), (.41, .02), (.12, .010), (0, .010)], (0, 0, .98), (.80, .50, .13), seg=36, rot=Q)
@make('Ruin_Arch', 3.2, dist=2.1)
def _(p):
    b = p['Solid']; rs = b.rs; ST = np.array((.40, .385, .35))
    for s in (-1, 1): [b.box((s * 1.15 + .03 * rs.randn(), .02 * rs.randn(), .22 + k * .44), (.29, .27, .21), ST * (.8 + .35 * rs.rand()), R(0, 0, rs.randn() * 4), bev=.04) for k in range(5)]
    for a in np.linspace(12, 168, 9)[:7]: t = math.radians(a); b.box((math.cos(t) * 1.15, 0, 2.2 + math.sin(t) * .95), (.27, .26, .20), ST * (.8 + .35 * rs.rand()), R(0, 90 - a, 0) @ R(0, 90, 0), bev=.04)
    b.blob((-1.5, .7, .12), (.38, .30, .24), ST, sub=2, seed=3, top=(.13, .24, .06)); b.box((1.75, -.6, .14), (.29, .27, .2), ST, R(8, 14, 30), bev=.04)
@make('Ruin_Pillar', 2, dist=2.4)
def _(p):
    b = p['Solid']; rs = b.rs; ST = np.array((.40, .385, .35)); b.box((0, 0, .08), (.42, .42, .14), ST, bev=.04); z = .2
    for k in range(3): b.lathe([(.25, 0), (.28, .03), (.28, .43), (.25, .46), (0, .46)], (.02 * k, 0, z), ST * (.8 + .35 * rs.rand()), seg=14); z += .47
    b.lathe([(.25, 0), (.28, .03), (.28, .55), (0, .60)], (.9, .5, .24), ST, seg=14, rot=R(88, 0, 35)); [b.tube([(math.cos(a) * .29, math.sin(a) * .29, .2), (math.cos(a + .8) * .30, math.sin(a + .8) * .30, .9), (math.cos(a + 1.4) * .29, math.sin(a + 1.4) * .29, 1.5)], [.02, .016, .008], (.10, .20, .05), seg=5) for a in (0, 2.4, 4.4)]
# ================================================================= fun things
@make('Bouncer', 1.1)
def _(p):
    b = p['Solid']; CAP, SP = (.70, .085, .05), (.95, .88, .72); b.lathe([(0, -.1), (.20, -.1), (.17, .20), (.16, .42), (.20, .52)], (0, 0, 0), SP, seg=18); l = p['Lid']; prof = [(.0, .48), (.20, .47), (.56, .44), (.66, .47)][::1]
    l.lathe([(.18, .52), (.62, .45)], (0, 0, 0), (.80, .66, .50), seg=32); l.lathe([(.62, .45), (.70, .49), (.70, .56), (.62, .68), (.46, .79), (.24, .86), (0, .885)], (0, 0, 0), CAP, seg=32, a=.03); rs = np.random.RandomState(4)
    for i in range(15): a = i * 2.4; r = .12 + .50 * (i / 15) ** .7; z = np.interp(r, (0, .24, .46, .62, .70), (.885, .86, .79, .68, .56)); sz = .05 + .04 * rs.rand(); n = unit((math.cos(a) * r * 1.3, math.sin(a) * r * 1.3, .9)); u = unit(np.cross(n, (0, 0, 1)) + 1e-6); v = np.cross(n, u); c = np.array((math.cos(a) * r, math.sin(a) * r, z)) + n * .010; l.add([c + n * .010] + [c + (u * math.cos(t) + v * math.sin(t)) * sz for t in np.linspace(0, 2 * math.pi, 13)[:-1]], [n] * 13, [SP] * 13, [(0, 0)] * 13, [(0, 1 + k, 1 + (k + 1) % 12) for k in range(12)])
@make('ZipPost', 2.8)
def _(p):
    b = p['Solid']; [b.tube([(s * .55, 0, -.4), (0, 0, 2.55)], .075, LOG2, seg=8, tip=END) for s in (-1, 1)]; b.tube([(0, .9, -.3), (0, 0, 2.45)], .065, LOG, seg=8, tip=END); b.lathe([(.10, 2.30), (.12, 2.33), (.12, 2.47), (.10, 2.50)], (0, 0, 0), CREAM, seg=12); b.box((0, -.10, 1.75), (.30, .02, .12), RED, R(6), bev=.01); [b.box((-.16 + k * .11, -.128, 1.75), (.035, .003, .05 - .02 * (k % 2)), CREAM, R(6), bev=.001) for k in range(4)]
@make('ZipHandle', .5, ground=False, tgt=(0, 0, -.2))
def _(p):
    b, m = p['Solid'], p['Metal']; m.box((0, 0, -.02), (.02, .07, .055), (.45, .46, .48), bev=.008); [m.lathe([(.032, -.012), (.022, 0), (.032, .012)], (0, y, .02), BRASS, seg=14, rot=R(0, 90)) for y in (-.04, .04)]; m.tube([(0, 0, -.07), (0, 0, -.27)], .010, IRON, seg=6); b.tube([(-.20, 0, -.28), (.20, 0, -.28)], .020, RED, seg=9)
@make('Ball', .8, dist=2.2)
def _(p):
    b = p['Solid']; bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20); o = bpy.context.object; V = np.array([v.co for v in o.data.vertices]); F = [tuple(f.vertices) for f in o.data.polygons]; bpy.data.objects.remove(o); cs = [(.88, .10, .06), (.95, .92, .84), (.08, .36, .72), (.95, .92, .84), (.96, .66, .06), (.95, .92, .84)]
    for f in F: c = V[list(f)].mean(0); k = int((math.atan2(c[1], c[0]) + math.pi) / (2 * math.pi) * 6) % 6; col = (.95, .92, .84) if abs(c[2]) > .965 else cs[k]; b.add(V[list(f)] * .36, V[list(f)], [col] * len(f), [(0, 0)] * len(f), [tuple(range(len(f)))])
@make('LilyPads', .5, d=(.5, -1, 1), dist=3)
def _(p):
    b = p['Solid']
    for i, (x, y, r, a0) in enumerate(((0, 0, .30, .4), (.52, .12, .22, 2), (-.30, .44, .25, 4), (.22, -.46, .20, 5.2))):
        T = np.linspace(a0 + .22, a0 + 2 * math.pi - .22, 20); V = [(x, y, .012)] + [(x + math.cos(t) * r, y + math.sin(t) * r, .016 + .010 * math.sin(5 * t)) for t in T]; b.add(V, [(0, 0, 1)] * 21, [(.22, .42, .10)] + [(.10, .32, .08)] * 20, [(0, 0)] * 21, [(0, k, k + 1) for k in range(1, 20)])
    for x, y in ((.05, .06), (-.26, .40)):
        for ring, (n, r, z) in enumerate(((8, .10, .05), (6, .06, .08))): [b.add([(x, y, .025), (x + math.cos(a - .3) * r * .6, y + math.sin(a - .3) * r * .6, .025 + z * .5), (x + math.cos(a) * r, y + math.sin(a) * r, .025 + z), (x + math.cos(a + .3) * r * .6, y + math.sin(a + .3) * r * .6, .025 + z * .5)], [unit((-math.cos(a) * .4, -math.sin(a) * .4, 1))] * 4, [(.95, .50, .62), (.96, .70, .78), (.98, .86, .90), (.96, .70, .78)], [(0, 0)] * 4, [(0, 1, 2, 3)]) for a in np.arange(n) * 2 * math.pi / n + ring * .4]
        b.lathe([(0, .03), (.018, .035), (.016, .06), (0, .065)], (x, y, 0), (.95, .70, .10), seg=8)
@make('Parrot', .34, dist=2.6, ground=False)
def _(p):
    b = p['Solid']; W = (1, 0, 0); BK = (.25, .23, .20); b.tube(spline([(0, .10, .05), (0, .03, .12), (0, -.02, .20), (0, -.035, .26)], 4), [.012, .026, .038, .046, .050, .050, .046, .040, .038, .038, .037, .034, .026][:13], W, seg=10, a=.03); b.lathe([(0, -.036), (.034, -.012), (.037, .012), (.02, .036), (0, .04)], (0, -.045, .27), W, seg=12, a=.02); b.tube(spline([(0, -.075, .275), (0, -.10, .272), (0, -.108, .245)], 3), [.017, .016, .014, .012, .010, .006, .003], BK, seg=7); [b.lathe([(0, 0), (.011, .002), (0, .006)], (s * .032, -.056, .280), (.93, .90, .82), seg=8, rot=R(0, s * 80)) for s in (-1, 1)]; [b.lathe([(0, 0), (.005, .003), (0, .005)], (s * .037, -.057, .281), (.01, .01, .01), seg=6, rot=R(0, s * 80)) for s in (-1, 1)]
    b.add([(-.022, .08, .07), (.022, .08, .07), (.014, .30, -.06), (-.014, .30, -.06)] * 2, [(0, .4, 1)] * 4 + [(0, -.4, -1)] * 4, [(.05, .20, .62)] * 8, [(0, 0)] * 8, [(0, 1, 2, 3), (7, 6, 5, 4)]); [b.tube([(s * .018, .0, .10), (s * .02, -.01, .0)], .006, BK, seg=5) for s in (-1, 1)]
    for s, n in ((-1, 'DoorL'), (1, 'DoorR')):                        # wings, folded flat out from the shoulder
        q = p[n]; V = [(s * .035, -.06, .20), (s * .16, -.075, .20), (s * .30, -.02, .20), (s * .24, .05, .20), (s * .13, .085, .20), (s * .035, .07, .20)]; C = [(1, 0, 0), (1, 0, 0), (.05, .20, .62), (.05, .20, .62), (.90, .62, .06), (.90, .62, .06)]; q.add(V + V, [(0, 0, 1)] * 6 + [(0, 0, -1)] * 6, C * 2, [(0, 0)] * 12, [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)])
@make('Thermos', .34, dist=2.8)
def _(p): b = p['Solid']; b.lathe([(0, 0), (.045, 0), (.047, .01), (.047, .19), (.036, .21)], (0, 0, 0), TEAL, seg=20); b.lathe([(.048, .055), (.049, .06), (.049, .075), (.048, .08)], (0, 0, 0), CREAM, seg=20); b.lathe([(.036, .205), (.038, .21), (.036, .275), (.030, .282), (0, .282)], (0, 0, 0), RED, seg=18); b.tube(spline([(.045, 0, .17), (.085, 0, .16), (.085, 0, .06), (.045, 0, .05)], 4), .008, IRON, seg=6)
@make('Peanuts', .3, dist=3)
def _(p):
    b = p['Solid']; b.lathe([(0, 0), (.085, 0), (.10, .05), (.095, .15), (.088, .19), (.098, .205), (.088, .205), (.08, .17), (0, .165)], (0, 0, 0), (.66, .50, .28), seg=16); b.lathe([(.101, .07), (.103, .08), (.102, .12), (.0995, .13)], (0, 0, 0), RED, seg=16); rs = b.rs
    for i in range(12): a, r = rs.rand() * 6.28, .07 * math.sqrt(rs.rand()); o = np.array((math.cos(a) * r, math.sin(a) * r, .180 + .012 * rs.rand())); d = unit(rs.randn(3) * (1, 1, .3)) * .013; b.tube([o - d * 1.7, o - d, o, o + d, o + d * 1.7], [.004, .0105, .007, .0105, .004], (.74, .50, .24), seg=6)
print('EXTRAS DONE')
