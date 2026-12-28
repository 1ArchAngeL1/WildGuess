"""Sculpting helpers: blend simple shapes into one smooth skinned mesh (runs inside Blender).

Axes are Blender's: Z up, characters face -Y, +X is the character's left.
Vertex colour RGB = palette masks (A, B, C; what is left over is D), alpha = ambient occlusion.
"""
import math, os
import bpy, numpy as np
from mathutils import Euler, Vector
try:
    import openvdb as vdb
except ImportError:
    import pyopenvdb as vdb

A, B, C, D = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0)


def rot(x=0, y=0, z=0):
    return np.array(Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix())


class Sculpt:
    def __init__(self):
        self.prims, self.paints = [], []

    # ---- shapes
    def cone(self, a, b, ra, rb, bone, col=A, k=.03):
        self.prims.append(('c', np.array(a, float), np.array(b, float), ra, rb, bone, col, k)); return self

    def ell(self, c, r, bone, col=A, k=.03, R=None):
        r = np.array([r] * 3 if np.isscalar(r) else r, float)
        self.prims.append(('e', np.array(c, float), r, R, None, bone, col, k)); return self

    def box(self, c, h, bone, col=A, k=.01, R=None, round=.01):
        self.prims.append(('b', np.array(c, float), np.array(h, float), R, round, bone, col, k)); return self

    def path(self, pts, radii, bones, col=A, k=.02):
        for i in range(len(pts) - 1):
            c = col[i] if isinstance(col, list) else col
            self.cone(pts[i], pts[i + 1], radii[i], radii[i + 1], bones[i] if isinstance(bones, list) else bones, c, k)
        return self

    def mirror(self, fn):
        fn(1, 'L'); fn(-1, 'R'); return self

    # ---- colour only
    def paint(self, c, r, col, R=None, soft=.12):
        r = np.array([r] * 3 if np.isscalar(r) else r, float)
        self.paints.append((np.array(c, float), r, R, col, soft)); return self

    # ---- evaluation
    @staticmethod
    def _d(pr, P):
        t = pr[0]
        if t == 'c':
            _, a, b, ra, rb = pr[:5]
            ba = b - a
            h = np.clip(((P - a) @ ba) / max(ba @ ba, 1e-9), 0, 1)
            return np.linalg.norm(P - a - h[:, None] * ba, axis=1) - (ra + (rb - ra) * h)
        if t == 'e':
            q = P - pr[1]
            if pr[3] is not None: q = q @ pr[3]
            k0 = np.linalg.norm(q / pr[2], axis=1); k1 = np.linalg.norm(q / pr[2] ** 2, axis=1)
            return np.where(k0 < 1e-6, -pr[2].min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
        q = P - pr[1]
        if pr[3] is not None: q = q @ pr[3]
        q = np.abs(q) - (pr[2] - pr[4])
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - pr[4]

    def dist(self, P):
        d = np.full(len(P), 1e3)
        for pr in self.prims:
            e, k = self._d(pr, P), pr[7]
            h = np.maximum(k - np.abs(d - e), 0) / k
            d = np.minimum(d, e) - h * h * k * .25
        return d

    def grad(self, P, e=.002):
        g = np.stack([self.dist(P + e * np.eye(3)[i]) - self.dist(P - e * np.eye(3)[i]) for i in range(3)], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def bounds(self):
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for pr in self.prims:
            if pr[0] == 'c':
                m = max(pr[3], pr[4]); lo = np.minimum(lo, np.minimum(pr[1], pr[2]) - m); hi = np.maximum(hi, np.maximum(pr[1], pr[2]) + m)
            else:
                m = np.linalg.norm(pr[2]) if pr[3] is not None else pr[2]
                lo = np.minimum(lo, pr[1] - m); hi = np.maximum(hi, pr[1] + m)
        return lo, hi

    def colours(self, P):
        D_ = np.stack([self._d(p, P) for p in self.prims]); w = np.exp(-(D_ - D_.min(0)) / .006)
        col = np.einsum('ij,ik->jk', w, np.array([p[6] for p in self.prims], float)) / w.sum(0)[:, None]
        for c, r, R, pc, soft in self.paints:
            q = P - c
            if R is not None: q = q @ R
            m = np.clip((1 + soft - np.linalg.norm(q / r, axis=1)) / (2 * soft), 0, 1)
            m = (m * m * (3 - 2 * m))[:, None]
            col = col * (1 - m) + np.array(pc, float) * m
        return col

    def weights(self, P, bones, sigma=.022):
        D_ = np.stack([self._d(p, P) for p in self.prims]); w = np.exp(-(D_ - D_.min(0)) / sigma)
        W = np.zeros((len(P), len(bones)))
        for i, p in enumerate(self.prims): W[:, bones.index(p[5])] += w[i]
        # keep the four strongest bones
        idx = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, idx, 0, 1)
        W[W < .02 * W.sum(1, keepdims=True)] = 0
        return W / W.sum(1, keepdims=True)

    # ---- meshing
    def mesh(self, name, voxel=.009, tris=6000, ao_field=None, extra_ao=1.0):
        lo, hi = self.bounds(); lo -= voxel * 4; hi += voxel * 4
        n = np.ceil((hi - lo) / voxel).astype(int)
        ax = [lo[i] + voxel * np.arange(n[i]) for i in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
        F = np.concatenate([self.dist(c) for c in np.array_split(G, max(1, len(G) // 400000))]).reshape(n)
        g = vdb.FloatGrid(voxel * 3); g.copyFromArray(np.clip(F, -voxel * 3, voxel * 3).astype(np.float32)); 
        pts, t3, q4 = g.convertToPolygons(isovalue=0., adaptivity=0.)
        V = np.asarray(pts, float) * voxel + lo
        faces = [tuple(int(i) for i in f) for f in q4] + [tuple(int(i) for i in f) for f in t3]
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], faces); me.update()
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        cnt = sum(len(f) - 2 for f in faces)
        if cnt > tris:
            m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = tris / cnt; m.use_collapse_triangulate = True
            me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            ob.modifiers.clear(); ob.data = me2; bpy.data.meshes.remove(me); me2.name = name; me = me2
        P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
        N = self.grad(P)
        fn = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3)
        fv = np.array([p.vertices[0] for p in me.polygons])
        if (fn * N[fv]).sum(1).mean() < 0: me.flip_normals()
        me.shade_smooth(); me.normals_split_custom_set_from_vertices([tuple(v) for v in N])
        # occlusion straight from the distance field
        field = ao_field or self.dist; ao = np.zeros(len(P))
        for s, w in ((.02, .30), (.05, .28), (.10, .24), (.18, .18)): ao += w * np.clip((s - field(P + N * s)) / s, 0, 1)
        ao = 1 - .85 * extra_ao * ao
        set_colours(me, np.c_[self.colours(P), ao])
        ob['wg_sculpt'] = 1; ob_cache[name] = (self, P)
        return ob


ob_cache = {}


def spline(pts, sub=4):
    P = np.array(pts, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2):
        for j in range(sub):
            t = j / sub; a, b, c, d = Q[i - 1:i + 3]
            o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return o + [P[-1]]


def set_colours(me, rgba):
    for a in list(me.color_attributes): me.color_attributes.remove(a)
    at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    at.data.foreach_set('color', rgba[li].astype(np.float32).ravel())


def armature(name, bones):
    """bones: list of (name, parent, head, tail)"""
    ar = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, ar); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h, t in bones:
        b = ar.edit_bones.new(n); b.head = h; b.tail = t
        if p: b.parent = ar.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return ob


def skin(ob, arm, names, sigma=.022):
    sc, P = ob_cache[ob.name]; W = sc.weights(P, names, sigma)
    apply_weights(ob, arm, names, W)


def apply_weights(ob, arm, names, W):
    for j, n in enumerate(names):
        nz = np.nonzero(W[:, j])[0]
        if len(nz) == 0: continue
        vg = ob.vertex_groups.new(name=n)
        for i in nz: vg.add([int(i)], float(W[i, j]), 'REPLACE')
    ob.parent = arm; m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = arm


def rigid(ob, arm, bone):
    apply_weights(ob, arm, [bone], np.ones((len(ob.data.vertices), 1)))


def eyeball(name, centres, r, iris=(.30, .14, .05), aim=(0, -1, 0), white=(.93, .90, .84), pupil=.42, iris_a=.92, out=.16, glint=.20):
    """Eyes with direct colours (they use the plain vertex-colour material)."""
    V, F, Cc, Nn = [], [], [], []
    seg = 20
    for c, s in centres:
        a = Vector(aim) + Vector((s * out, 0, 0)); q = Vector((0, 0, 1)).rotation_difference(a.normalized())
        rings = [0, pupil * .6, pupil, pupil + .03, iris_a - .1, iris_a, iris_a + .04, 1.3, 1.7, 2.1, 2.6, math.pi]
        cols = [(.012, .01, .01)] * 3 + [iris] * 2 + [tuple(x * .45 for x in iris)] + [white] * 6
        base = len(V)
        for ri, th in enumerate(rings):
            for j in range(seg):
                ph = 2 * math.pi * j / seg
                n = q @ Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
                V.append(tuple(Vector(c) + n * r)); Nn.append(tuple(n)); Cc.append((*cols[ri], 1))
        for ri in range(len(rings) - 1):
            for j in range(seg):
                k = (j + 1) % seg
                F.append((base + ri * seg + j, base + (ri + 1) * seg + j, base + (ri + 1) * seg + k, base + ri * seg + k))
        # catch-light
        hc = Vector(c) + (q @ Vector((0, 0, 1))) * r * .90 + Vector((r * .30, 0, r * .36)); base = len(V); hs = 8
        for i in range(5):
            th = math.pi * i / 4
            for j in range(hs):
                ph = 2 * math.pi * j / hs; n = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
                V.append(tuple(hc + n * r * glint)); Nn.append(tuple(n)); Cc.append((1.6, 1.6, 1.6, 1))
        for i in range(4):
            for j in range(hs):
                k = (j + 1) % hs; F.append((base + i * hs + j, base + (i + 1) * hs + j, base + (i + 1) * hs + k, base + i * hs + k))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); me.validate(clean_customdata=False)
    me.shade_smooth(); set_colours(me, np.array(Cc))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); ob_cache.clear()


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                             bake_space_transform=not any(o.type == 'ARMATURE' for o in objs), colors_type='LINEAR', mesh_smooth_type='OFF',
                             add_leaf_bones=False, bake_anim=False, use_tspace=False, object_types={'MESH', 'ARMATURE', 'EMPTY'})
    print('EXPORTED', path, {o.name: len(o.data.polygons) for o in objs if o.type == 'MESH'})


# ---- previews
def pal_mat(name, cols, direct=False, rough=.8):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); bsdf.inputs['Roughness'].default_value = rough
    at = N.new('ShaderNodeVertexColor'); at.layer_name = 'Col'
    if direct: L.new(at.outputs['Color'], bsdf.inputs['Base Color']); return m
    sep = N.new('ShaderNodeSeparateColor'); L.new(at.outputs['Color'], sep.inputs[0]); prev = None
    base = N.new('ShaderNodeRGB'); base.outputs[0].default_value = (*cols[3], 1); prev = base.outputs[0]
    for i in range(3):
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        cin = [s for s in mx.inputs if s.type == 'RGBA']; L.new(sep.outputs[i], mx.inputs[0]); L.new(prev, cin[0]); cin[1].default_value = (*cols[i], 1)
        prev = next(s for s in mx.outputs if s.type == 'RGBA')
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
    cin = [s for s in mul.inputs if s.type == 'RGBA']; L.new(prev, cin[0]); L.new(at.outputs['Alpha'], cin[1])
    L.new(next(s for s in mul.outputs if s.type == 'RGBA'), bsdf.inputs['Base Color']); return m


def shoot(path, target, dist, dirs, size=(420, 520), lens=60, samples=24):
    """Render the scene from several directions into one strip."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.view_transform = 'AgX'
    if not sc.world: sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True; bg = next((n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg: bg.inputs[0].default_value = (.55, .68, .80, 1); bg.inputs[1].default_value = .7
    su = bpy.data.lights.new('s', 'SUN'); su.energy = 3.4; su.angle = .1; su.color = (1, .93, .8); so = bpy.data.objects.new('s', su); so.rotation_euler = (.75, .25, .6); sc.collection.objects.link(so)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = lens; sc.collection.objects.link(cam); sc.camera = cam
    ims = []
    for i, d in enumerate(dirs):
        v = Vector(d).normalized(); cam.location = Vector(target) + v * dist; cam.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{path}_{i}.png'; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath); a = np.empty(size[0] * size[1] * 4, np.float32); im.pixels.foreach_get(a); ims.append(a.reshape(size[1], size[0], 4)); os.remove(sc.render.filepath)
    S = np.concatenate(ims, 1); im = bpy.data.images.new('strip', S.shape[1], S.shape[0]); im.pixels.foreach_set(S.ravel()); im.filepath_raw = path + '.png'; im.file_format = 'PNG'; im.save()
    bpy.data.objects.remove(so); bpy.data.objects.remove(cam)
