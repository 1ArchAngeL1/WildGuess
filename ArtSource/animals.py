"""NPC wildlife: deer, boar and rabbit on one quadruped skeleton layout."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from wg_sdf import *
outdir = sys.argv[sys.argv.index('--') + 1]; prev = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else None
m = lambda p, s: (p[0] * s, p[1], p[2])

def rig(name, hipz, hy, sy, chz, neck, head, nose, tail, fx, fel, fw, hx, hk, hh, eye):
    """fel/fw = front elbow & wrist, hk/hh = hind knee & hock; feet sit on z=0"""
    B_ = [('root', None, (0, 0, 0), (0, 0, .1)), ('hips', 'root', (0, hy, hipz), (0, (hy + sy) / 2, (hipz + chz) / 2)), ('chest', 'hips', (0, (hy + sy) / 2, (hipz + chz) / 2), (0, sy, chz)),
          ('neck', 'chest', (0, sy, chz), neck), ('head', 'neck', neck, nose), ('eyes', 'head', (0, eye[1], eye[2]), (0, eye[1], eye[2] + .03)), ('tail0', 'hips', tail[0], tail[1])]
    for s, n in ((1, 'L'), (-1, 'R')):
        B_ += [(f'arm.{n}', 'chest', m((fx, sy, chz - .04), s), m(fel, s)), (f'fore.{n}', f'arm.{n}', m(fel, s), m(fw, s)), (f'hand.{n}', f'fore.{n}', m(fw, s), (fw[0] * s, fw[1] - .03, 0)),
               (f'thigh.{n}', 'hips', m((hx, hy, hipz - .02), s), m(hk, s)), (f'shin.{n}', f'thigh.{n}', m(hk, s), m(hh, s)), (f'foot.{n}', f'shin.{n}', m(hh, s), (hh[0] * s, hh[1] - .03, 0))]
    return armature(name, B_), [b[0] for b in B_]

def finish(name, b, arm, names, vox, tris, eyes, r, pal, i):
    body = b.mesh('Body', vox, tris); skin(body, arm, names, .02); e = eyeball('Eyes', [(m(eyes, s), s * 4.2) for s in (1, -1)], r, iris=(.09, .035, .01), white=(.10, .05, .03), pupil=.8); rigid(e, arm, 'eyes')
    export(f'{outdir}/{name}.fbx', [arm, body, e])
    if prev:
        body.data.materials.append(pal_mat('p', pal)); e.data.materials.append(pal_mat('e', None, True, .1)); h = b.bounds()[1][2]
        shoot(f'{prev}_{i}', (0, 0, h * .5), h * 3.4, [(.8, -1, .2), (1, 0, .1), (-.6, 1, .3)], size=(480, 420), lens=50)
# palette: A coat, B belly/light, C hoof/antler/nose, D dark accent
# ---- deer
reset(); arm, nm = rig('DeerRig', .86, .36, -.26, .88, (0, -.44, 1.20), None, (0, -.68, 1.20), [(0, .52, .90), (0, .60, .80)], .095, (.10, -.24, .56), (.10, -.27, .22), .10, (.115, .28, .60), (.105, .44, .30), (.075, -.52, 1.265))
b = Sculpt(); b.ell((0, .34, .86), (.165, .21, .17), 'hips', k=.08).ell((0, .05, .85), (.16, .28, .165), 'chest', k=.10).ell((0, -.22, .88), (.155, .19, .19), 'chest', k=.08)
b.cone((0, -.28, .95), (0, -.44, 1.20), .115, .072, 'neck', k=.06).ell((0, -.48, 1.245), (.075, .098, .080), 'head', k=.03).cone((0, -.52, 1.225), (0, -.66, 1.185), .056, .036, 'head', k=.03).ell((0, -.692, 1.195), (.023, .016, .017), 'head', C, k=.008)
for i in range(3): b.cone((0, .50 + i * .012, .915 - i * .02), (0, .575 + i * .01, .84 - i * .03), .034, .010, 'tail0', B if i else A, k=.02)
def limb(s, n):
    P = lambda *p: m(p, s)
    b.cone(P(.085, -.24, .84), P(.10, -.24, .56), .085, .042, f'arm.{n}', k=.05).cone(P(.10, -.24, .56), P(.10, -.27, .22), .036, .024, f'fore.{n}', k=.02).cone(P(.10, -.27, .22), P(.10, -.285, .07), .024, .025, f'hand.{n}', k=.01).cone(P(.10, -.29, .055), P(.10, -.30, .022), .027, .032, f'hand.{n}', C, k=.006)
    b.cone(P(.085, .36, .82), P(.115, .28, .60), .125, .066, f'thigh.{n}', k=.06).cone(P(.115, .28, .60), P(.105, .44, .30), .056, .028, f'shin.{n}', k=.025).cone(P(.105, .44, .30), P(.105, .42, .07), .026, .026, f'foot.{n}', k=.01).cone(P(.105, .415, .055), P(.105, .405, .022), .028, .033, f'foot.{n}', C, k=.006)
    b.ell(P(.125, -.445, 1.32), (.024, .040, .075), 'head', k=.015, R=rot(18, s * 62, 0)).ell(P(.128, -.458, 1.325), (.012, .026, .052), 'head', B, k=.004, R=rot(18, s * 62, 0))
    A0 = [(.035, -.455, 1.31), (.085, -.40, 1.44), (.160, -.40, 1.56), (.150, -.46, 1.68)]; T = spline([P(*p) for p in A0], 5); b.path(T, list(np.linspace(.017, .007, len(T))), 'head', C, k=.006)
    b.cone(P(.075, -.41, 1.415), P(.080, -.52, 1.50), .012, .006, 'head', C, k=.006).cone(P(.150, -.40, 1.55), P(.215, -.44, 1.64), .010, .006, 'head', C, k=.006)
b.mirror(limb); b.paint((0, -.02, .70), (.12, .50, .10), B, soft=.25); b.paint((0, -.38, 1.00), (.06, .12, .16), B, soft=.3); b.paint((0, -.60, 1.165), (.05, .10, .035), B, soft=.3); b.paint((0, .56, .84), (.11, .07, .12), B, soft=.3)
rs = np.random.RandomState(2)
for i in range(34):
    y = -.20 + .62 * rs.rand(); a = (.25 + 1.0 * rs.rand()) * (1 if i % 2 else -1); b.paint((math.sin(a) * .175, y, .86 + math.cos(a) * .175), (.020,) * 3, B, soft=.4)
finish('Deer', b, arm, nm, .0105, 8000, (.066, -.525, 1.262), .0185, [(.44, .19, .07), (.86, .70, .50), (.10, .06, .04), (.1, .05, .03)], 0)
# ---- boar
reset(); arm, nm = rig('BoarRig', .50, .30, -.22, .54, (0, -.36, .56), None, (0, -.68, .42), [(0, .47, .56), (0, .55, .48)], .10, (.115, -.22, .30), (.115, -.23, .12), .10, (.125, .24, .32), (.115, .33, .15), (.09, -.47, .60))
b = Sculpt(); b.ell((0, .24, .50), (.195, .24, .20), 'hips', k=.08).ell((0, -.12, .54), (.205, .28, .235), 'chest', k=.10).cone((0, -.30, .55), (0, -.44, .53), .175, .125, 'neck', k=.06)
b.ell((0, -.44, .53), (.125, .14, .125), 'head', k=.04).cone((0, -.50, .49), (0, -.66, .415), .090, .058, 'head', k=.04).cone((0, -.665, .412), (0, -.690, .405), .060, .058, 'head', C, k=.008)
for s in (1, -1): b.paint((s * .020, -.75, .408), (.012, .03, .014), D, soft=.3)
for i in range(13):                                              # bristled mane
    y = -.42 + i * .055; z = .66 + .118 * math.sin((i + 2.2) / 14 * math.pi) - i * .004; b.cone((0, y, z - .03), (0, y + .055, z + .055), .042, .008, 'chest' if y < .08 else 'hips', D, k=.03)
b.path(spline([(0, .43, .56), (0, .50, .57), (0, .54, .51), (0, .56, .43)], 4), list(np.linspace(.018, .010, 13)), 'tail0', A, k=.01).ell((0, .562, .415), (.020, .018, .034), 'tail0', D, k=.01)
def limb(s, n):
    P = lambda *p: m(p, s)
    b.cone(P(.10, -.20, .46), P(.115, -.22, .30), .100, .058, f'arm.{n}', k=.05).cone(P(.115, -.22, .30), P(.115, -.23, .12), .050, .036, f'fore.{n}', D, k=.03).cone(P(.115, -.23, .12), P(.115, -.24, .05), .036, .036, f'hand.{n}', D, k=.01).cone(P(.115, -.245, .045), P(.115, -.25, .022), .036, .040, f'hand.{n}', C, k=.006)
    b.cone(P(.10, .26, .44), P(.125, .24, .32), .125, .075, f'thigh.{n}', k=.05).cone(P(.125, .24, .32), P(.115, .33, .15), .062, .038, f'shin.{n}', D, k=.03).cone(P(.115, .33, .15), P(.115, .315, .05), .036, .036, f'foot.{n}', D, k=.01).cone(P(.115, .31, .045), P(.115, .305, .022), .036, .040, f'foot.{n}', C, k=.006)
    b.ell(P(.105, -.385, .665), (.046, .022, .066), 'head', k=.015, R=rot(-12, s * 28, 0)).ell(P(.108, -.402, .665), (.028, .012, .044), 'head', C, k=.005, R=rot(-12, s * 28, 0))
    b.path(spline([P(.055, -.60, .375), P(.095, -.625, .385), P(.105, -.640, .445)], 4), list(np.linspace(.017, .006, 9)), 'head', B, k=.006)
b.mirror(limb); b.paint((0, -.60, .37), (.09, .12, .05), B, soft=.5)
finish('Boar', b, arm, nm, .0105, 7500, (.092, -.515, .585), .0165, [(.17, .095, .055), (.72, .62, .46), (.42, .22, .18), (.055, .03, .02)], 1)
# ---- rabbit
reset(); arm, nm = rig('RabbitRig', .17, .10, -.09, .17, (0, -.13, .235), None, (0, -.25, .25), [(0, .19, .19), (0, .23, .21)], .045, (.052, -.10, .09), (.052, -.12, .04), .055, (.075, .04, .11), (.070, .15, .045), (.05, -.19, .28))
b = Sculpt(); b.ell((0, .09, .155), (.095, .115, .108), 'hips', k=.04).ell((0, -.05, .155), (.078, .10, .085), 'chest', k=.05).cone((0, -.09, .18), (0, -.14, .235), .062, .055, 'neck', k=.03)
b.ell((0, -.165, .262), (.062, .072, .060), 'head', k=.02).ell((0, -.215, .245), (.040, .036, .032), 'head', B, k=.02).ell((0, -.250, .258), (.010, .008, .007), 'head', C, k=.004).ell((0, .205, .195), .040, 'tail0', B, k=.01)
def limb(s, n):
    P = lambda *p: m(p, s)
    b.cone(P(.045, -.08, .14), P(.052, -.10, .09), .036, .026, f'arm.{n}', k=.02).cone(P(.052, -.10, .09), P(.052, -.12, .035), .024, .019, f'fore.{n}', k=.01).cone(P(.052, -.12, .025), P(.052, -.145, .020), .021, .020, f'hand.{n}', B, k=.008)
    b.cone(P(.06, .09, .15), P(.075, .04, .11), .075, .050, f'thigh.{n}', k=.03).cone(P(.075, .04, .11), P(.070, .13, .045), .036, .026, f'shin.{n}', k=.02).cone(P(.070, .13, .026), P(.074, .01, .022), .025, .024, f'foot.{n}', B, k=.012)
    b.path(spline([P(.026, -.150, .31), P(.034, -.130, .37), P(.041, -.112, .43), P(.045, -.100, .485)], 4), list(np.interp(np.linspace(0, 3, 13), [0, 1, 2, 3], [.019, .025, .024, .006])), 'head', k=.008).cone(P(.029, -.168, .345), P(.040, -.138, .435), .010, .012, 'head', C, k=.004)
b.mirror(limb); b.paint((0, -.09, .08), (.06, .16, .06), B, soft=.4)
finish('Rabbit', b, arm, nm, .0055, 4500, (.049, -.195, .278), .0135, [(.50, .33, .19), (.90, .84, .74), (.75, .42, .36), (.2, .1, .05)], 2)
