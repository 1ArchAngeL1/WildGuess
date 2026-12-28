"""Modular monkey: one skeleton, swappable Body / Head / Ears / Hair / Tail / Accessory parts.
   Blender -b --python monkey.py -- <out.fbx> [preview_prefix]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from wg_sdf import *
import wg_sdf as W

out = sys.argv[sys.argv.index('--') + 1]; prev = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else None
reset()

SH, EL, WR, HT = (.13, .01, .71), (.32, .025, .555), (.50, .0, .40), (.575, -.01, .335)
HP, KN, AN, TO = (.085, .02, .385), (.13, -.025, .215), (.135, .035, .055), (.145, -.10, .025)
TAIL = [(0, .10, .42), (0, .24, .40), (0, .39, .43), (0, .52, .52), (0, .60, .65), (0, .61, .80), (0, .55, .93)]
m = lambda p, s: (p[0] * s, p[1], p[2])
bones = [('root', None, (0, 0, 0), (0, 0, .1)), ('hips', 'root', (0, .02, .42), (0, .02, .53)), ('spine', 'hips', (0, .02, .53), (0, .01, .65)),
         ('chest', 'spine', (0, .01, .65), (0, .005, .76)), ('neck', 'chest', (0, .005, .76), (0, 0, .82)), ('head', 'neck', (0, 0, .82), (0, 0, 1.08)),
         ('eyes', 'head', (0, -.13, .935), (0, -.13, .985))]
for s, n in ((1, 'L'), (-1, 'R')):
    bones += [(f'arm.{n}', 'chest', m(SH, s), m(EL, s)), (f'fore.{n}', f'arm.{n}', m(EL, s), m(WR, s)), (f'hand.{n}', f'fore.{n}', m(WR, s), m(HT, s)),
              (f'thigh.{n}', 'hips', m(HP, s), m(KN, s)), (f'shin.{n}', f'thigh.{n}', m(KN, s), m(AN, s)), (f'foot.{n}', f'shin.{n}', m(AN, s), m(TO, s))]
for i in range(6): bones.append((f'tail{i}', 'hips' if i == 0 else f'tail{i-1}', TAIL[i], TAIL[i + 1]))
names = [b[0] for b in bones]
arm = armature('MonkeyRig', bones)

# palette: A fur, B light fur (belly, brows), C bare skin (face, hands), D dark accent
# ------------------------------------------------------------------ body
b = Sculpt()
b.ell((0, .03, .43), (.125, .115, .115), 'hips').ell((0, .0, .54), (.135, .122, .13), 'spine', k=.05).ell((0, .012, .68), (.128, .105, .105), 'chest', k=.05)
b.cone((0, .012, .72), (0, 0, .84), .082, .085, 'neck', k=.04)
def limb(s, n):
    P = lambda p: m(p, s)
    b.ell(P((.115, .012, .705)), (.07, .065, .068), f'arm.{n}', k=.04)
    b.cone(P(SH), P(EL), .053, .043, f'arm.{n}', k=.03)
    mid = tuple((np.array(EL) * .55 + np.array(WR) * .45)); b.cone(P(EL), P(mid), .044, .050, f'fore.{n}', k=.02).cone(P(mid), P(WR), .050, .036, f'fore.{n}', k=.02)
    # hand
    d = np.array(HT) - np.array(WR); d /= np.linalg.norm(d); side = np.array((.08, -1, .05)); side /= np.linalg.norm(side); w = np.array(WR)
    b.cone(P(w), P(w + d * .055), .030, .036, f'hand.{n}', C, k=.018)
    for i, off in enumerate((-.030, -.010, .011, .030)):
        a0 = w + d * .06 + side * off; a1 = a0 + d * (.050 + .008 * (i in (1, 2))) + side * off * .35; a2 = a1 + d * .022 + np.array((-.022, 0, -.014))
        b.cone(P(a0), P(a1), .0135, .0125, f'hand.{n}', C, k=.008).cone(P(a1), P(a2), .0125, .0115, f'hand.{n}', C, k=.006)
    t0 = w + d * .025 + side * .025; b.cone(P(t0), P(t0 + side * .042 + d * .022), .015, .012, f'hand.{n}', C, k=.01)
    # leg
    b.cone(P(HP), P(KN), .083, .056, f'thigh.{n}', k=.04).cone(P(KN), P(AN), .053, .034, f'shin.{n}', k=.025)
    b.cone(P((.135, .05, .034)), P((.143, -.055, .030)), .033, .036, f'foot.{n}', C, k=.018)
    for i, off in enumerate((-.028, -.009, .011, .030)):
        x = .143 + off; b.cone(P((x, -.07, .024)), P((x + off * .3, -.128 - .006 * (i in (1, 2)), .018)), .0150, .0135, f'foot.{n}', C, k=.008)
    b.cone(P((.112, -.01, .028)), P((.078, -.055, .020)), .016, .013, f'foot.{n}', C, k=.012)
b.mirror(limb)
b.ell((0, -.095, .70), (.045, .03, .05), 'chest', B, k=.04)                                   # chest tuft
for x in (-.03, 0, .03): b.cone((x, -.105, .70), (x * 1.3, -.120, .635), .022, .006, 'chest', B, k=.02)
b.paint((0, -.15, .57), (.105, .13, .175), B, soft=.18)
body = b.mesh('Body_Std', .0085, 9000); skin(body, arm, names)

# chubbier torso variant shares the limbs
b2 = Sculpt(); b2.prims = list(b.prims); b2.paints = list(b.paints)
b2.ell((0, -.03, .52), (.165, .155, .145), 'spine', k=.05); b2.ell((0, .03, .43), (.15, .13, .12), 'hips', k=.05); b2.paints[0] = (np.array((0, -.19, .55)), np.array((.125, .15, .18)), None, B, .18)
body2 = b2.mesh('Body_Chubby', .0085, 9000); skin(body2, arm, names)
sk = lambda p: np.minimum(b.dist(p), h1.dist(p))

# ------------------------------------------------------------------ heads
def head(name, skull, muzzle, muzzle_r, brow, cheek, face, eye_z=.935):
    h = Sculpt()
    h.ell((0, .01, .925), skull, 'head').cone((0, .005, .80), (0, .005, .88), .075, .10, 'head', k=.05)
    for s in (1, -1):
        h.ell((s * .072, -.068, .872), cheek, 'head', k=.05)
        h.cone((s * .018, -.135, eye_z + .048), (s * .085, -.112, eye_z + .046), brow, brow * .8, 'head', k=.03)
    h.ell(muzzle, muzzle_r, 'head', C, k=.045)
    y = muzzle[1] - muzzle_r[1]
    h.ell((0, y + .006, muzzle[2] + muzzle_r[2] * .55), (.024, .016, .016), 'head', C, k=.014)
    for f in face: h.paint(*f[:2], C, soft=.10)
    for s in (1, -1):                                                                       # nostrils + smile
        h.paint((s * .010, y - .008, muzzle[2] + muzzle_r[2] * .52), (.007, .012, .006), D, soft=.3)
        for i in range(7):
            a = i / 6; h.paint((s * (.004 + a * muzzle_r[0] * .72), y + .055 * a * a, muzzle[2] - muzzle_r[2] * .28 + .026 * a * a), (.0105, .030, .0055), D, soft=.35)
    return h
h1 = head('a', (.158, .148, .150), (0, -.128, .858), (.082, .066, .055), .026, .068, [((-.055, -.15, .935), (.062, .07, .062)), ((.055, -.15, .935), (.062, .07, .062)), ((0, -.16, .87), (.085, .08, .06))])
h2 = head('b', (.150, .150, .152), (0, -.150, .856), (.070, .090, .056), .034, .060, [((-.052, -.15, .93), (.055, .07, .056)), ((.052, -.15, .93), (.055, .07, .056)), ((0, -.17, .88), (.066, .11, .07))])
h3 = head('c', (.172, .150, .148), (0, -.118, .862), (.072, .058, .046), .020, .080, [((-.058, -.15, .925), (.082, .08, .078)), ((.058, -.15, .925), (.082, .08, .078)), ((0, -.16, .865), (.105, .08, .062))])
for s in (1, -1):
    for i in range(3): h3.cone((s * .125, -.03, .885 - i * .025), (s * (.205 - i * .014), -.005, .865 - i * .042), .034, .008, 'head', B, k=.03)   # cheek whiskers
    h2.paint((s * .040, -.20, .885), (.016, .07, .022), B, soft=.35)
heads = [h.mesh(n, .0065, 5200, ao_field=lambda p, h=h: np.minimum(h.dist(p), b.dist(p))) for h, n in ((h1, 'Head_Classic'), (h2, 'Head_Long'), (h3, 'Head_Round'))]
for o in heads: skin(o, arm, names)
eyes = eyeball('Eyes', [((.054, -.128, .935), 1), ((-.054, -.128, .935), -1)], .034, iris=(.42, .17, .04)); rigid(eyes, arm, 'eyes')

# ------------------------------------------------------------------ ears
def ears(kind):
    e = Sculpt()
    for s in (1, -1):
        R = rot(0, 0, s * 28)
        if kind == 0:
            e.ell((s * .175, .015, .925), (.050, .020, .056), 'head', A, k=.02, R=R); e.ell((s * .180, .000, .925), (.036, .014, .042), 'head', C, k=.008, R=R); e.cone((s * .13, .01, .92), (s * .165, .012, .92), .03, .024, 'head', k=.02)
        elif kind == 1:
            e.ell((s * .205, .015, .950), (.078, .020, .082), 'head', A, k=.02, R=R); e.ell((s * .212, -.002, .950), (.060, .014, .064), 'head', C, k=.008, R=R); e.cone((s * .13, .01, .93), (s * .18, .012, .94), .034, .026, 'head', k=.02)
        else:
            e.ell((s * .165, .015, .945), (.040, .020, .046), 'head', A, k=.02, R=R)
            for i in range(4): e.cone((s * .165, .015, .955), (s * (.235 - i * .022), .02, .985 + i * .030), .026, .006, 'head', B, k=.02)
            e.ell((s * .165, .000, .940), (.026, .014, .031), 'head', C, k=.006, R=R)
    return e
ear = [ears(i).mesh(n, .006, 1500) for i, n in enumerate(('Ears_Round', 'Ears_Big', 'Ears_Tufted'))]
# ------------------------------------------------------------------ hair
def hair(kind):
    h = Sculpt()
    if kind == 0:      # crest
        for i in range(8):
            a = math.radians(-38 + i * 21); c = np.array((0, math.sin(a) * .13 + .01, .925 + math.cos(a) * .135)); d = np.array((0, math.sin(a - .15), math.cos(a - .15)))
            h.cone(c, c + d * (.085 + .025 * math.sin(i * 1.7)) + np.array((0, .03, 0)), .040, .009, 'head', D, k=.025)
    elif kind == 1:    # capuchin cap
        h.ell((0, .025, .985), (.142, .135, .105), 'head', D, k=.03)
        for i in range(5): h.cone(((i - 2) * .036, -.09, 1.055), ((i - 2) * .046, -.142, 1.022 - abs(i - 2) * .006), .030, .009, 'head', D, k=.02)
    else:              # messy tuft
        rs = np.random.RandomState(4)
        for i in range(15):                                                                    # locks swept back over the skull
            x = (rs.rand() - .5) * .15; y0 = -.085 + .012 * i; z0 = .925 + .150 * math.sqrt(max(.05, 1 - (x / .17) ** 2 - (y0 / .17) ** 2))
            c = np.array((x, y0, z0)); q = c + (x * .35, .055 + .03 * rs.rand(), .050 - .004 * i); e = q + (x * .3, .055, -.012)
            h.cone(c, q, .036, .026, 'head', D, k=.018).cone(q, e, .026, .007, 'head', D, k=.018)
    return h
hairs = [hair(i).mesh(n, .0065, 1500) for i, n in enumerate(('Hair_Crest', 'Hair_Cap', 'Hair_Tuft'))]
# ------------------------------------------------------------------ tails
def tail(kind):
    t = Sculpt(); base = [(0, .055, .43)] + TAIL[1:]; sub = 4
    P = spline(base, sub); bn = [f'tail{i // sub}' for i in range(len(P) - 1)]; u = np.linspace(0, 6, len(P))
    rad = lambda r: list(np.interp(u, range(7), r))
    if kind == 0: t.path(P, rad([.034, .028, .025, .023, .021, .019, .016]), bn, k=.012)
    elif kind == 1: t.path(P, rad([.034, .030, .036, .048, .058, .050, .012]), bn, [A if i < 19 else B for i in range(len(P) - 1)], k=.02)
    else: t.path(P, rad([.036, .034, .036, .037, .036, .034, .024]), bn, [D if i > 5 and i // 2 % 2 else A for i in range(len(P) - 1)], k=.012)
    return t
tails = [tail(i).mesh(n, .0075, 1500) for i, n in enumerate(('Tail_Slim', 'Tail_Fluffy', 'Tail_Ringed'))]
# ------------------------------------------------------------------ accessories (palette: A cloth, B trim, C skin/yellow, D dark)
s0 = Sculpt()                                                                                  # flower behind the ear
fc = np.array((.135, -.055, 1.035))
for i in range(6):
    a = i * math.pi / 3; o = np.array((math.cos(a) * .7, -.35, math.sin(a))) * .036; s0.ell(fc + o, (.024, .013, .024), 'head', A, k=.006)
s0.ell(fc + (0.004, -.022, 0), (.017, .014, .017), 'head', B, k=.004)
s1 = Sculpt(); n = 18                                                                          # neckerchief
for i in range(n):
    a, c = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; f = lambda t: (math.sin(t) * .112, .012 - math.cos(t) * .108, .770 - .018 * math.cos(t))
    s1.cone(f(a), f(c), .022, .022, 'neck', A, k=.012)
s1.ell((0, -.105, .748), (.030, .022, .024), 'chest', A, k=.01); s1.cone((.005, -.115, .745), (.045, -.142, .665), .020, .010, 'chest', A, k=.01); s1.cone((-.005, -.115, .745), (-.038, -.145, .678), .020, .010, 'chest', A, k=.01)
s2 = Sculpt()                                                                                  # acorn-cap hat
s2.ell((0, .015, 1.075), (.112, .108, .055), 'head', A, k=.02).cone((0, .02, 1.12), (.02, .03, 1.175), .014, .010, 'head', D, k=.015)
for i in range(18):
    a = 2 * math.pi * i / 18; s2.ell((math.cos(a) * .105, .015 + math.sin(a) * .102, 1.062), .021, 'head', B, k=.012)
acc = [o.mesh(n, .006, 1600) for o, n in ((s0, 'Acc_Flower'), (s1, 'Acc_Scarf'), (s2, 'Acc_Acorn'))]
for o in ear + hairs + tails + acc: skin(o, arm, names)

allp = [body, body2, *heads, eyes, *ear, *hairs, *tails, *acc]
export(out, [arm] + allp)

if prev:
    sets = [([body, heads[0], ear[0], hairs[2], tails[0]], [(.42, .20, .07), (.83, .58, .33), (.86, .52, .36), (.20, .08, .03)]),
            ([body2, heads[2], ear[2], hairs[1], tails[2], acc[1]], [(.16, .17, .21), (.78, .76, .72), (.75, .47, .38), (.02, .02, .03)]),
            ([body, heads[1], ear[1], hairs[0], tails[1], acc[0]], [(.74, .33, .07), (.95, .78, .48), (.55, .42, .50), (.35, .08, .03)])]
    em = pal_mat('eye', None, True, .15); eyes.data.materials.append(em)
    am = [pal_mat('sc', [(.62, .07, .06), (.95, .8, .3), (0, 0, 0), (.1, .05, .02)]), pal_mat('fl', [(.9, .25, .45), (1, .75, .15), (0, 0, 0), (0, 0, 0)])]
    for k, (parts, pal) in enumerate(sets):
        for o in allp: o.hide_render = o not in parts and o is not eyes
        mt = pal_mat('p%d' % k, pal)
        for o in parts: o.data.materials.clear(); o.data.materials.append(am[0] if o is acc[1] else am[1] if o is acc[0] else mt)
        shoot(f'{prev}_{k}', (0, .1, .56), 3.6, [(0.25, -1, .12), (1, -.25, .1), (.5, 1, .3)])
