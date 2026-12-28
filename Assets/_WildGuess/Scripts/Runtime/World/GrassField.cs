using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;

namespace WildGuess
{
    /// <summary>
    /// Grows the grass in chunks at start-up, so none of it has to be stored in the project. Short grass is only drawn close by.
    /// Tall grass is drawn however far away it is, thinned out to fewer and wider blades: what hides a monkey nearby must hide it from a sniper too.
    /// </summary>
    [ExecuteAlways]
    public class GrassField : MonoBehaviour
    {
        public Material material, tallMaterial; public float density = 13, chunk = 11; [Range(.2f, 1.2f)] public float height = .44f; public int seed = 7; readonly List<Object> made = new();
        void OnEnable() => Grow(); void OnDisable() { foreach (var o in made) if (o) { if (Application.isPlaying) Destroy(o); else DestroyImmediate(o); } made.Clear(); Shader.SetGlobalVectorArray(PushId, new Vector4[8]); }

        [StructLayout(LayoutKind.Sequential)] struct Blade { public Vector3 p; public uint n; public Color32 c; public ushort u, v; }
        static readonly VertexAttributeDescriptor[] layout = { new(VertexAttribute.Position), new(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4), new(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4), new(VertexAttribute.TexCoord0, VertexAttributeFormat.Float16, 2) };
        static uint Pack(Vector3 n) { uint B(float f) => (uint)(byte)(sbyte)Mathf.RoundToInt(Mathf.Clamp(f, -1, 1) * 127); return B(n.x) | B(n.y) << 8 | B(n.z) << 16; }
        class Heap
        {
            public readonly List<Blade> V = new(8192); public readonly List<int> T = new(16384); static readonly ushort half = Mathf.FloatToHalf(.75f);
            /// <summary>One blade: a strip that narrows to a point, bent more towards the tip.</summary>
            public void Add(Vector3 o, float a, float w, float h, float lean, uint n, Color lo, Color hi, int joints, float ear = 0)
            {
                var d = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)); var s = new Vector3(-d.z, 0, d.x) * w; int k = V.Count; for (int j = 0; j <= joints; j++)
                {
                    float t = j / (float)joints, wide = j == joints ? 0 : 1 - .45f * t * t + (ear > 0 && j == joints - 1 ? ear : 0); var p = o + Vector3.up * (h * t) + d * (lean * t * t); var c = Color.Lerp(lo, hi, ear > 0 && j >= joints - 1 ? 1.25f : t); c.a = .50f + .50f * t; var b = new Blade { n = n, c = c, u = half, v = Mathf.FloatToHalf(.5f + .49f * t) }; if (j == joints) { b.p = p; V.Add(b); } else { b.p = p - s * wide; V.Add(b); b.p = p + s * wide; V.Add(b); }
                }
                for (int j = 0; j < joints; j++) { int q = k + j * 2; if (j == joints - 1) { T.Add(q); T.Add(q + 2); T.Add(q + 1); } else { T.Add(q); T.Add(q + 2); T.Add(q + 1); T.Add(q + 1); T.Add(q + 2); T.Add(q + 3); } }
            }
            public Mesh Make()
            {
                if (V.Count == 0) return null; var m = new Mesh { name = "Grass", hideFlags = HideFlags.DontSave }; m.SetVertexBufferParams(V.Count, layout); m.SetVertexBufferData(V, 0, 0, V.Count); bool big = V.Count > 65000; if (big) { m.SetIndexBufferParams(T.Count, IndexFormat.UInt32); m.SetIndexBufferData(T, 0, 0, T.Count); } else { var s = new ushort[T.Count]; for (int i = 0; i < s.Length; i++) s[i] = (ushort)T[i]; m.SetIndexBufferParams(s.Length, IndexFormat.UInt16); m.SetIndexBufferData(s, 0, 0, s.Length); }
                m.SetSubMesh(0, new SubMeshDescriptor(0, T.Count)); m.RecalculateBounds(); m.UploadMeshData(true); return m;
            }
        }

        void Grow()
        {
            float R = WorldShape.Extent; int n = Mathf.CeilToInt(R / chunk); int side = n * 2; var low = new Heap[side * side]; var near = new Heap[side * side]; var far = new Heap[side * side]; _ = WorldShape.Stairways; _ = WorldShape.Wreck;                     // ready before several threads ask for it
            System.Threading.Tasks.Parallel.For(0, side * side, i => { int cx = i % side - n, cz = i / side - n; if (new Vector2((cx + .5f) * chunk, (cz + .5f) * chunk).magnitude > R + chunk || WorldShape.Coast(new Vector2((cx + .5f) * chunk, (cz + .5f) * chunk)) > chunk) return; Fill(cx, cz, low[i] = new Heap(), near[i] = new Heap(), far[i] = new Heap()); });
            for (int i = 0; i < low.Length; i++)
            {
                if (low[i] == null) continue; Show(low[i].Make(), material, Layers.Grass, transform); var a = near[i].Make(); var b = far[i].Make(); if (!a) continue;
                var g = New("Tall grass", 0, transform); var lod = g.AddComponent<LODGroup>(); var ra = Show(a, tallMaterial, 0, g.transform); if (b) lod.SetLODs(new[] { new LOD(.56f, new Renderer[] { ra }), new LOD(.004f, new Renderer[] { Show(b, tallMaterial, 0, g.transform) }) }); else lod.SetLODs(new[] { new LOD(.004f, new Renderer[] { ra }) }); lod.RecalculateBounds();
            }
        }
        GameObject New(string name, int layer, Transform parent) { var go = new GameObject(name) { hideFlags = HideFlags.DontSave | HideFlags.HideInHierarchy, layer = layer }; go.transform.SetParent(parent, false); made.Add(go); return go; }
        Renderer Show(Mesh m, Material look, int layer, Transform parent) { if (!m) return null; var go = New("Grass chunk", layer, parent); go.AddComponent<MeshFilter>().sharedMesh = m; var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = look; r.shadowCastingMode = ShadowCastingMode.Off; made.Add(m); return r; }

        void Fill(int cx, int cz, Heap low, Heap near, Heap far)
        {
            float R = WorldShape.Extent; var rng = new System.Random(seed + cx * 977 + cz * 3571); float F() => (float)rng.NextDouble();
            for (int i = 0, count = (int)(chunk * chunk * density); i < count; i++)
            {
                float x = (cx + F()) * chunk, z = (cz + F()) * chunk; var p2 = new Vector2(x, z); if (p2.magnitude > R) continue; float inland = -WorldShape.Coast(p2) - WorldShape.Sand(p2); if (inland < 1 + F() * 3.5f) continue; float path = WorldShape.PathDistance(p2); if (path < .85f + F() * .5f) continue; float pad = WorldShape.PadDistance(p2); if (pad < -.6f + F() * 1.4f) continue; float y = WorldShape.Height(x, z); if (y < WorldShape.WaterLevel + .22f) continue; bool steps = false; foreach (var s in WorldShape.Stairways) if (s.Off(p2, out _) < s.width * .5f + .45f) steps = true; if (steps) continue;
                float warm = Mathf.PerlinNoise(x * .05f + 9, z * .05f + 3), cool = Mathf.PerlinNoise(x * .043f + 70, z * .043f + 21), patch = Mathf.PerlinNoise(x * .11f + 40, z * .11f + 40), tall = WorldShape.Tall(p2); var up = Pack(Vector3.Lerp(WorldShape.Normal(x, z), Vector3.up, .4f).normalized); var g = new Vector3(x, y - .03f, z);
                Color lo = new Color(.022f, .100f, .034f), hi = Color.Lerp(new Color(.135f, .430f, .070f), new Color(.380f, .560f, .085f), Mathf.Clamp01(warm * 1.9f - .55f)); hi = Color.Lerp(hi, new Color(.060f, .335f, .165f), Mathf.Clamp01(cool * 2.2f - .95f)); if (F() < .07f) hi = Color.Lerp(hi, new Color(.62f, .50f, .17f), .75f); hi *= .85f + F() * .3f;      // fresh, lime and blue-green drifts, with a few dry blades
                if (tall > .12f && F() < tall)
                {
                    Color th = Color.Lerp(hi, new Color(.46f, .47f, .15f), .30f + F() * .25f), tl = new Color(.026f, .085f, .028f); int blades = 5; bool thin = F() < .46f; for (int b = 0; b < blades; b++)
                    {
                        float a = F() * 6.283f, h = Mathf.Lerp(.62f, 1.22f, tall) * (.72f + F() * .45f); var o = g + new Vector3(F() - .5f, 0, F() - .5f) * .26f; near.Add(o, a, .015f + F() * .013f, h, h * (.12f + F() * .34f), up, tl, th, 3, F() < .16f ? .9f : 0); if (thin && b < 3) far.Add(o, a, .052f + F() * .02f, h, h * (.12f + F() * .30f), up, tl, th, 2);
                    }
                    continue;
                }
                {
                    float h = height * (.45f + patch * 1.05f) * (.7f + F() * .6f) * Mathf.Clamp01((path - .5f) * .6f) * Mathf.Lerp(.55f, 1, inland * .14f); if (h < .07f || F() > .42f + patch) continue;
                    for (int b = 0; b < 3; b++) { float a = F() * 6.283f, bh = h * (.65f + F() * .5f); low.Add(g + new Vector3(F() - .5f, 0, F() - .5f) * .14f, a, .013f + F() * .011f, bh, bh * (.18f + F() * .42f), up, lo, hi, 2); }
                }
            }
        }

        // ------------------------------------------------------------ whoever walks through it
        static readonly int PushId = Shader.PropertyToID("_WGPush"); readonly Vector4[] push = new Vector4[8]; readonly Dictionary<Transform, (Vector3 at, float next)> steps = new(); readonly List<(float d, Transform t, float r)> crowd = new(); float sweep;
        void Update()
        {
            if (!Application.isPlaying) return; var cam = Camera.main; if (!cam) return; var eye = cam.transform.position; crowd.Clear(); foreach (var m in MonkeyAvatar.All) if (m && m.Mode == MoveMode.Ground) crowd.Add(((m.transform.position - eye).sqrMagnitude, m.transform, .62f)); foreach (var h in HunterAvatar.All) if (h) crowd.Add(((h.transform.position - eye).sqrMagnitude, h.transform, .85f)); crowd.Sort((a, b) => a.d.CompareTo(b.d));
            for (int i = 0; i < 8; i++) { if (i >= crowd.Count || crowd[i].d > 60 * 60) { push[i] = default; continue; } var p = crowd[i].t.position; push[i] = new Vector4(p.x, p.y, p.z, crowd[i].r); } Shader.SetGlobalVectorArray(PushId, push);
            if ((sweep -= Time.deltaTime) > 0) return; sweep = .1f; foreach (var (d, t, r) in crowd) { if (d > 26 * 26) break; var p = t.position; if (!steps.TryGetValue(t, out var was)) was = (p, 0); float v = Vector3.Distance(p, was.at) / .1f; if (v is > 1.3f and < 15 && Time.time > was.next && WorldShape.Tall(p) > .5f) { Sfx.Play(GameConfig.Get.rustle, p, Mathf.Clamp(v * .07f, .12f, .42f), 20, .22f); was.next = Time.time + Mathf.Clamp(1.5f / v, .24f, .7f); } steps[t] = (p, was.next); } if (steps.Count > 200) steps.Clear();
        }
    }
}
