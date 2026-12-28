using UnityEngine;

namespace WildGuess
{
    /// <summary>
    /// What the local hunter holds is drawn through a narrower lens than the world. A wide view would stretch hands and guns at the edge of the picture;
    /// this way they keep their shape and their place on the screen, whatever the view angle is.
    /// </summary>
    public static class InHand
    {
        public const float View = 50; const uint Bit = 128; static readonly int id = Shader.PropertyToID("_WGInHand"); /// <summary>How much larger things in the hands are drawn right now.</summary>
        public static float Scale { get; private set; } = 1; /// <summary>0 in the open, 1 with something solid right in front: then the hands and the gun are drawn over it.</summary>
        public static float Front { get; set; }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void Clear() { Scale = 1; Front = 0; Shader.SetGlobalVector(id, Vector4.zero); }

        public static void Mark(GameObject g, bool on) { foreach (var r in g.GetComponentsInChildren<Renderer>(true)) Mark(r, on); }
        public static void Mark(Renderer r, bool on) => r.renderingLayerMask = on ? r.renderingLayerMask | Bit : r.renderingLayerMask & ~Bit;
        public static void Set(Camera c) { Scale = Mathf.Tan(c.fieldOfView * .5f * Mathf.Deg2Rad) / Mathf.Tan(View * .5f * Mathf.Deg2Rad); Shader.SetGlobalVector(id, new Vector4(Scale, Front, 0, 0)); }
        /// <summary>Where a point on something in the hands appears to be, in the world.</summary>
        public static Vector3 Seen(Vector3 p) { var c = Camera.main; if (!c) return p; var q = c.transform.InverseTransformPoint(p); q.x *= Scale; q.y *= Scale; return c.transform.TransformPoint(q); }
    }
}
