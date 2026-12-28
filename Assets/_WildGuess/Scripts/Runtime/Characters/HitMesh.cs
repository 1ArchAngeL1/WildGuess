using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    public enum Zone : byte { Body, Head, Limb, Tail }

    /// <summary>
    /// Finds what a bullet or a blade touches. There are no boxes or balls around the animals: the line is tested against every triangle of the skin,
    /// ears and tail, in exactly the pose that is on the screen. Between an arm and the ribs there is nothing to hit.
    /// </summary>
    public static class HitMesh
    {
        public struct Hit { public Huntable who; public Vector3 point, normal; public float distance; public Zone zone; public byte part; }
        /// <summary>The bones a body falls apart into, and the numbers they travel under.</summary>
        public static readonly string[] Parts = { "hips", "chest", "neck", "head", "arm.L", "arm.R", "fore.L", "fore.R", "thigh.L", "thigh.R", "shin.L", "shin.R", "tail0", "tail1", "tail2", "tail3", "tail4", "tail5", "spine", "hand.L", "hand.R", "foot.L", "foot.R", "eyes" };

        class Shape { public int[] tris; public byte[] part; }
        class Skin { public SkinnedMeshRenderer r; public Mesh mesh; public Shape shape; public Vector3[] at; public Bounds box; public int frame = -1; }
        class Body { public Skin[] skins; }
        static readonly Dictionary<Mesh, Shape> shapes = new(); static readonly Dictionary<Huntable, Body> bodies = new(); static readonly List<Vector3> buffer = new(8192);
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void Clear() { shapes.Clear(); bodies.Clear(); }
        public static void Forget(Huntable h) { if (!bodies.Remove(h, out var b)) return; foreach (var s in b.skins) if (s.mesh) Object.Destroy(s.mesh); }

        static byte PartOf(string bone) { int i = System.Array.IndexOf(Parts, bone); return (byte)(i < 0 ? 0 : i); }
        public static Zone ZoneOf(int part) => part switch { 2 or 3 or 23 => Zone.Head, >= 4 and <= 11 or >= 19 and <= 22 => Zone.Limb, >= 12 and <= 17 => Zone.Tail, _ => Zone.Body };

        static Shape ShapeOf(SkinnedMeshRenderer r)
        {
            var m = r.sharedMesh; if (shapes.TryGetValue(m, out var s)) return s; var bones = System.Array.ConvertAll(r.bones, b => PartOf(b ? b.name : "")); var w = m.boneWeights; s = new Shape { tris = m.triangles, part = new byte[w.Length] }; for (int i = 0; i < w.Length; i++) s.part[i] = bones[w[i].boneIndex0]; return shapes[m] = s;       // the first weight is the largest
        }
        static Body BodyOf(Huntable h) { if (bodies.TryGetValue(h, out var b)) return b; var r = h.GetComponentsInChildren<SkinnedMeshRenderer>(true); b = new Body { skins = System.Array.ConvertAll(r, x => new Skin { r = x }) }; return bodies[h] = b; }

        static void Bake(Skin s)
        {
            if (s.frame == Time.frameCount) return; s.frame = Time.frameCount; s.shape ??= ShapeOf(s.r); if (!s.mesh) s.mesh = new Mesh { name = "Hit skin" }; s.r.BakeMesh(s.mesh, true); s.mesh.GetVertices(buffer); if (s.at == null || s.at.Length != buffer.Count) s.at = new Vector3[buffer.Count]; buffer.CopyTo(s.at);
            Vector3 lo = s.at[0], hi = lo; foreach (var v in s.at) { lo = Vector3.Min(lo, v); hi = Vector3.Max(hi, v); } s.box = new Bounds((lo + hi) * .5f, hi - lo + Vector3.one * .002f);
        }

        /// <summary>The first animal on the way from a to b that is still standing.</summary>
        public static bool Trace(Vector3 a, Vector3 b, out Hit hit)
        {
            hit = default; float len = Vector3.Distance(a, b), best = len; if (len < 1e-5f) return false; var d = (b - a) / len;
            foreach (var h in Huntable.All)
            {
                if (!h || h.IsDown) continue; var to = h.Centre - a; float t = Mathf.Clamp(Vector3.Dot(to, d), 0, best); if ((to - d * t).sqrMagnitude > h.Reach * h.Reach) continue;
                foreach (var s in BodyOf(h).skins) { if (!s.r || !s.r.gameObject.activeInHierarchy) continue; Bake(s); if (Through(s, a, d, ref best, out int tri, out var n)) { hit.who = h; hit.distance = best; hit.point = a + d * best; hit.normal = n; hit.part = s.shape.part[s.shape.tris[tri]]; hit.zone = ZoneOf(hit.part); } }
            }
            return hit.who;
        }

        /// <summary>A bullet does not stop in an arm: when the chest or the head is right behind it, that is what it reaches.</summary>
        public static void Deeper(ref Hit hit, Vector3 d, float depth)
        {
            if (hit.zone is Zone.Body or Zone.Head) return; var end = hit.point + d * depth; var a = hit.point + d * .004f; for (int i = 0; i < 8 && Trace(a, end, out var next); i++) { if (next.who == hit.who && next.zone is Zone.Body or Zone.Head) { if (next.who == hit.who) { hit.zone = next.zone; hit.part = next.part; } return; } a = next.point + d * .004f; if (Vector3.Dot(end - a, d) < .004f) return; }
        }

        static bool Through(Skin s, Vector3 a, Vector3 d, ref float best, out int found, out Vector3 normal)
        {
            found = -1; normal = -d; var tf = s.r.transform.worldToLocalMatrix; var o = tf.MultiplyPoint3x4(a); var u = tf.MultiplyVector(d); if (!s.box.IntersectRay(new Ray(o, u), out float near) || near > best * u.magnitude) return false; var at = s.at; var tr = s.shape.tris; float ux = u.x, uy = u.y, uz = u.z;
            for (int i = 0; i < tr.Length; i += 3)
            {
                Vector3 p0 = at[tr[i]], p1 = at[tr[i + 1]], p2 = at[tr[i + 2]]; float ax = p1.x - p0.x, ay = p1.y - p0.y, az = p1.z - p0.z, bx = p2.x - p0.x, by = p2.y - p0.y, bz = p2.z - p0.z, px = uy * bz - uz * by, py = uz * bx - ux * bz, pz = ux * by - uy * bx, det = ax * px + ay * py + az * pz; if (det > -1e-12f && det < 1e-12f) continue;
                float inv = 1 / det, tx = o.x - p0.x, ty = o.y - p0.y, tz = o.z - p0.z, v = (tx * px + ty * py + tz * pz) * inv; if (v < 0 || v > 1) continue; float qx = ty * az - tz * ay, qy = tz * ax - tx * az, qz = tx * ay - ty * ax, w = (ux * qx + uy * qy + uz * qz) * inv; if (w < 0 || v + w > 1) continue; float t = (bx * qx + by * qy + bz * qz) * inv; if (t < 0 || t >= best) continue; best = t; found = i;
            }
            if (found < 0) return false; var e = Vector3.Cross(at[tr[found + 1]] - at[tr[found]], at[tr[found + 2]] - at[tr[found]]); normal = s.r.transform.TransformDirection(e).normalized; if (Vector3.Dot(normal, d) > 0) normal = -normal; return true;
        }

        // ------------------------------------------------------------ how thick each part of a body is, for the ragdoll
        public struct Limb { public Vector3 centre, axis; public float radius, half; }
        /// <summary>Measures a part of the body in its present pose: the cylinder around all skin that hangs on these bones.</summary>
        public static bool Measure(Huntable h, ICollection<int> parts, Vector3 from, Vector3 axis, out Limb limb)
        {
            limb = default; float lo = 1e9f, hi = -1e9f; spread.Clear(); foreach (var s in BodyOf(h).skins) { if (!s.r || !s.r.gameObject.activeInHierarchy) continue; Bake(s); var m = s.r.transform.localToWorldMatrix; for (int i = 0; i < s.at.Length; i += 2) { if (!parts.Contains(s.shape.part[i])) continue; var v = m.MultiplyPoint3x4(s.at[i]) - from; float t = Vector3.Dot(v, axis); lo = Mathf.Min(lo, t); hi = Mathf.Max(hi, t); spread.Add(v - axis * t); } }
            if (spread.Count < 8) return false; var mid = Vector3.zero; foreach (var v in spread) mid += v; mid /= spread.Count; float r = 0; foreach (var v in spread) r += (v - mid).magnitude; limb.radius = r / spread.Count; limb.centre = from + mid + axis * ((lo + hi) * .5f); limb.axis = axis; limb.half = (hi - lo) * .5f; return true;
        }
        static readonly List<Vector3> spread = new();
    }
}
