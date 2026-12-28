using UnityEngine;

namespace WildGuess
{
    /// <summary>The visible shaft of a lamp in misty air.</summary>
    public static class LightBeam
    {
        static Mesh cone; [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => cone = null;

        /// <summary>An open cone along +Z, one metre long and one metre wide at the far end; uv.y runs along it.</summary>
        static Mesh Cone()
        {
            if (cone) return cone; const int seg = 28, rings = 7; var v = new Vector3[(seg + 1) * rings]; var n = new Vector3[v.Length]; var u = new Vector2[v.Length]; var t = new int[seg * (rings - 1) * 6]; int k = 0;
            for (int r = 0; r < rings; r++) for (int s = 0; s <= seg; s++) { float f = r / (rings - 1f), a = s * Mathf.PI * 2 / seg; int i = r * (seg + 1) + s; f *= f; var d = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0); v[i] = d * f + Vector3.forward * f; n[i] = d; u[i] = new Vector2(s / (float)seg, f); if (r < rings - 1 && s < seg) { t[k++] = i; t[k++] = i + 1; t[k++] = i + seg + 1; t[k++] = i + 1; t[k++] = i + seg + 2; t[k++] = i + seg + 1; } }
            return cone = new Mesh { name = "Beam", vertices = v, normals = n, uv = u, triangles = t, bounds = new Bounds(new Vector3(0, 0, .5f), new Vector3(2, 2, 1)) };
        }

        public static Renderer Make(Transform parent, float length, float radius, Material m)
        {
            var g = new GameObject("Beam"); g.transform.SetParent(parent, false); g.transform.localScale = new Vector3(radius, radius, length); g.AddComponent<MeshFilter>().sharedMesh = Cone(); var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; return r;
        }
    }
}
