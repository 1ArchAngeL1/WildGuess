using System;
using System.Collections.Generic;
using UnityEngine;

namespace WildGuess
{
    /// <summary>A tree monkeys can use. The curves come from the same generator that built the mesh, so hands land on the bark.</summary>
    public class ClimbTree : MonoBehaviour
    {
        [Serializable] public class Curve { public Vector4[] points; }   // local xyz, w = radius

        public int id; [Tooltip("A vine strung between two trees: no trunk, only something to hang from")] public bool rope;
        public Curve trunk;
        public Curve[] branches;

        Vector3[] trunkW; float[] trunkR; Vector3[][] branchW; float[][] branchR; float[] branchLen;
        public Vector3 BasePos { get; private set; }
        public float TrunkHeight { get; private set; }
        public int BranchCount => branches.Length;

        void OnEnable() { Cache(); TreeRegistry.Add(this); }
        void OnDisable() => TreeRegistry.Remove(this);

        public void Cache()
        {
            float s = transform.lossyScale.x; BasePos = transform.position; Convert(trunk, s, out trunkW, out trunkR); TrunkHeight = trunkW[^1].y - BasePos.y;
            branchW = new Vector3[branches.Length][]; branchR = new float[branches.Length][]; branchLen = new float[branches.Length];
            for (int i = 0; i < branches.Length; i++) { Convert(branches[i], s, out branchW[i], out branchR[i]); for (int k = 1; k < branchW[i].Length; k++) branchLen[i] += Vector3.Distance(branchW[i][k - 1], branchW[i][k]); }
        }

        void Convert(Curve c, float s, out Vector3[] p, out float[] r)
        {
            p = new Vector3[c.points.Length]; r = new float[c.points.Length];
            for (int i = 0; i < p.Length; i++) { p[i] = transform.TransformPoint(c.points[i]); r[i] = c.points[i].w * s; }
        }

        /// <summary>Trunk axis at a height above the roots.</summary>
        public void Trunk(float h, out Vector3 axis, out float radius, out Vector3 up)
        {
            float y = BasePos.y + h; int i = 0; while (i < trunkW.Length - 2 && trunkW[i + 1].y < y) i++;
            float t = Mathf.InverseLerp(trunkW[i].y, trunkW[i + 1].y, y);
            axis = Vector3.Lerp(trunkW[i], trunkW[i + 1], t); radius = Mathf.Lerp(trunkR[i], trunkR[i + 1], t); up = (trunkW[i + 1] - trunkW[i]).normalized;
        }

        public float BranchLength(int b) => branchLen[b];

        /// <summary>Point on a branch, s metres from the trunk.</summary>
        public void Branch(int b, float s, out Vector3 p, out float radius, out Vector3 dir)
        {
            var w = branchW[b]; float left = Mathf.Clamp(s, 0, branchLen[b] - .001f); int i = 0;
            for (; i < w.Length - 2; i++) { float l = Vector3.Distance(w[i], w[i + 1]); if (left <= l) break; left -= l; }
            float t = left / Mathf.Max(.001f, Vector3.Distance(w[i], w[i + 1]));
            p = Vector3.Lerp(w[i], w[i + 1], t); radius = Mathf.Lerp(branchR[b][i], branchR[b][i + 1], t);
            var a = (w[i + 1] - w[i]).normalized; var n = i + 2 < w.Length ? (w[i + 2] - w[i + 1]).normalized : a; dir = Vector3.Slerp(a, n, t).normalized;
        }

        public float ClosestOnBranch(int b, Vector3 q, out float s)
        {
            var w = branchW[b]; float best = 1e9f, run = 0; s = 0;
            for (int i = 0; i < w.Length - 1; i++)
            {
                var d = w[i + 1] - w[i]; float l = d.magnitude, t = Mathf.Clamp01(Vector3.Dot(q - w[i], d) / (l * l)), e = (w[i] + d * t - q).sqrMagnitude;
                if (e < best) { best = e; s = run + t * l; }
                run += l;
            }
            return Mathf.Sqrt(best);
        }

        /// <summary>Compass angle (radians) at which a branch leaves the trunk.</summary>
        public float BranchAngle(int b) { var d = branchW[b][^1] - branchW[b][0]; return Mathf.Atan2(d.z, d.x); }
        public float BranchHeight(int b) => branchW[b][0].y - BasePos.y;
    }

    public struct Grip { public ClimbTree tree; public int branch; public float s; public Vector3 point; public bool Valid => tree != null; }

    public static class TreeRegistry
    {
        static readonly List<ClimbTree> trees = new(); static readonly Dictionary<int, ClimbTree> byId = new();
        public static IReadOnlyList<ClimbTree> All => trees;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { trees.Clear(); byId.Clear(); }
        public static void Add(ClimbTree t) { if (!trees.Contains(t)) trees.Add(t); byId[t.id] = t; }
        public static void Remove(ClimbTree t) { trees.Remove(t); byId.Remove(t.id); }
        public static ClimbTree Get(int id) => byId.TryGetValue(id, out var t) ? t : null;

        public static ClimbTree NearestTrunk(Vector3 p, float reach, out float height)
        {
            ClimbTree best = null; float bd = reach; height = 0;
            foreach (var t in trees)
            {
                if (t.rope) continue; float h = p.y - t.BasePos.y; if (h < -1 || h > t.TrunkHeight - .5f || (t.BasePos - p).sqrMagnitude > 700) continue;
                t.Trunk(Mathf.Max(0, h), out var a, out float r, out _); float d = Vector2.Distance(new Vector2(a.x, a.z), new Vector2(p.x, p.z)) - r;
                if (d < bd) { bd = d; best = t; height = Mathf.Max(0, h); }
            }
            return best;
        }

        public static Grip NearestBranch(Vector3 p, float reach)
        {
            var g = new Grip(); float bd = reach;
            foreach (var t in trees)
            {
                if (Flat(t.BasePos - p) > (t.rope ? 60 : 90)) continue;
                for (int b = 0; b < t.BranchCount; b++) { float d = t.ClosestOnBranch(b, p, out float s); if (d < bd && s > .35f) { bd = d; g = Make(t, b, s); } }
            }
            return g;
        }

        /// <summary>Best branch to jump to: roughly where the player looks and within leaping range.</summary>
        public static Grip FindLeap(Vector3 from, Vector3 aim, ClimbTree tree, int branch, float maxDist = 9.5f, float cone = 42f)
        {
            var g = new Grip(); float best = 1e9f; aim = aim.normalized; float lim = Mathf.Cos(cone * Mathf.Deg2Rad);
            foreach (var t in trees)
            {
                if (Flat(t.BasePos - from) > 330) continue;
                for (int b = 0; b < t.BranchCount; b++)
                {
                    if (t == tree && b == branch) continue; float len = t.BranchLength(b);
                    for (int k = 0; k < 6; k++)
                    {
                        float s = len * (.28f + .13f * k); t.Branch(b, s, out var p, out _, out _); var d = p - from; float m = d.magnitude; if (m < 1.7f || m > maxDist || d.y > 2.6f) continue;
                        float c = Vector3.Dot(d / m, aim); if (c < lim) continue; float score = (1 - c) * 14 + m * .11f + Mathf.Max(0, d.y) * .25f; if (score < best) { best = score; g = Make(t, b, s); }
                    }
                }
            }
            return g;
        }

        public static Grip Make(ClimbTree t, int b, float s) { t.Branch(b, s, out var p, out _, out _); return new Grip { tree = t, branch = b, s = s, point = p }; }
        static float Flat(Vector3 v) => v.x * v.x + v.z * v.z;
    }
}
