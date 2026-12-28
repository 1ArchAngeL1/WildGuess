using UnityEngine;

namespace WildGuess
{
    /// <summary>Finds an edge to pull yourself up on: crates, walls, roofs, the deck of the wreck.</summary>
    public static class Ledge
    {
        public static bool Find(Vector3 p, Vector3 ahead, float radius, float tall, float low, float high, out Vector3 top)
        {
            top = default; ahead.y = 0; if (ahead.sqrMagnitude < .01f) return false; ahead.Normalize(); if (Physics.Raycast(p + Vector3.up * (tall * .6f), Vector3.up, high, Layers.World) && Physics.Raycast(p + Vector3.up * (tall * .6f), Vector3.up, out var roof, high, Layers.World) && roof.distance < .5f) return false;
            for (float d = radius + .22f; d < radius + .75f; d += .16f)
            {
                var o = p + ahead * d + Vector3.up * (high + .12f); if (Physics.CheckSphere(o, .06f, Layers.World) || !Physics.Raycast(o, Vector3.down, out var h, high + .12f - low, Layers.World) || h.normal.y < .7f) continue;
                var t = h.point; if (Physics.CheckCapsule(t + Vector3.up * (radius + .05f), t + Vector3.up * Mathf.Max(radius + .06f, tall * .8f - radius), radius * .8f, Layers.World)) continue; var over = new Vector3(p.x, t.y + .1f, p.z); if (Physics.CheckSphere(over + Vector3.up * radius, radius * .7f, Layers.World)) continue; top = t; return true;
            }
            return false;
        }
        /// <summary>The way up: first straight up with the hands on the edge, then forward onto it.</summary>
        public static Vector3 Path(Vector3 from, Vector3 to, float t) { float y = Mathf.SmoothStep(0, 1, Mathf.Clamp01(t / .72f)), f = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.45f, 1, t)); var p = Vector3.Lerp(from, to, f); p.y = Mathf.Lerp(from.y, to.y + .03f, y); return p; }
        public static float Time(float height) => .32f + .26f * height;
    }
}
