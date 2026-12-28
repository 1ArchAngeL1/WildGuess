using UnityEngine;

namespace WildGuess
{
    /// <summary>The shape of the island. Terrain, sea, grass and the level builder all read the same functions.</summary>
    public static class WorldShape
    {
        /// <summary>No part of the island that can be walked on is further out than this.</summary>
        public const float Extent = 140f; const float Round = 107f;
        public const float WaterLevel = -.55f; /// <summary>How far out people can go before the current turns them round: they wade first, then swim.</summary>
        public const float Wade = 30f;

        public readonly struct Pad
        {
            public readonly Vector2 pos; public readonly float yaw, height, inner, outer;
            public Pad(float x, float z, float yaw, float height, float inner, float outer) { pos = new Vector2(x, z); this.yaw = yaw; this.height = height; this.inner = inner; this.outer = outer; }
            public Vector3 World(Vector3 local) => new Vector3(pos.x, height, pos.y) + Quaternion.Euler(0, yaw, 0) * local;
        }

        /// <summary>The laboratory everything started in. Its door faces the hunters' camp in the south, the hole in its wall the north-east.</summary>
        public static readonly Pad Lab = new Pad(0, 0, 172, 1.0f, 8.6f, 15f);
        public static readonly Pad Cabin = new Pad(-45, 18, 113, .8f, 7.2f, 12f);
        public static readonly Pad Tower = new Pad(43, 38, 200, 5.6f, 6.2f, 18f);
        public static readonly Pad Observatory = new Pad(47, -51, -43, 7.6f, 7f, 22f);
        public static readonly Pad Shed = new Pad(-30, -54, 28, .5f, 3.4f, 7f);
        public static readonly Pad Camp = new Pad(6, -78, 0, .45f, 5.0f, 10f);
        public static readonly Pad Lighthouse = new Pad(-24, 99, 160, 3.6f, 9.0f, 18f);
        public static readonly Pad Shrine = new Pad(73, -5, -90, 1.1f, 6f, 12f);
        /// <summary>An old stepped temple in the west: stairs on two sides, a dark chamber inside.</summary>
        public static readonly Pad Temple = new Pad(-70, -20, 74, 1.4f, 11.5f, 19f);
        /// <summary>A house in a giant tree, with a staircase winding round the trunk.</summary>
        public static readonly Pad Treehouse = new Pad(37, 81, 205, 1.0f, 5.4f, 11f);
        public static readonly Vector2 Pond = new Vector2(15, -31); public const float PondRadius = 10f;
        public static readonly Pad[] Pads = { Lab, Cabin, Tower, Observatory, Shed, Camp, Lighthouse, Shrine, Temple, Treehouse };
        /// <summary>Compass directions from the middle of the island.</summary>
        public static readonly Vector2 BeachDir = new Vector2(-.10f, -.995f).normalized, HeadDir = Lighthouse.pos.normalized, JettyDir = new Vector2(-.66f, -.75f).normalized, WreckDir = new Vector2(-.93f, .37f).normalized;

        static Vector2 P(Pad p, float x, float z) { var w = p.World(new Vector3(x, 0, z)); return new Vector2(w.x, w.z); }
        public static readonly Vector2[][] Paths =
        {
            new[] { P(Lab, 0, 6.6f), new Vector2(-1, -21), new Vector2(-4, -40), new Vector2(1, -60), Camp.pos },
            new[] { P(Lab, 7.6f, .15f), new Vector2(-19, 5), new Vector2(-32, 10), P(Cabin, 0, 6.2f) },
            new[] { P(Lab, -5.6f, -5.4f), new Vector2(18, 17), new Vector2(29, 24), P(Tower, -3.05f, 3.6f) },
            new[] { new Vector2(29, 24), new Vector2(39, 9), new Vector2(50, -9), new Vector2(61, -28), new Vector2(66, -43), P(Observatory, 0, -5.4f) },
            new[] { new Vector2(50, -9), new Vector2(60, -6), P(Shrine, 0, 3.6f) },
            new[] { P(Lab, -5.6f, -5.4f), new Vector2(4, 28), new Vector2(-6, 48), new Vector2(-9, 68), new Vector2(-15, 82), P(Lighthouse, 0, 9.2f) },
            new[] { new Vector2(-19, 5), new Vector2(-25, -14), new Vector2(-26, -36), P(Shed, 0, 2.4f) },
            new[] { P(Shed, -1, 2.6f), new Vector2(-43, -55), JettyDir * 93 },
            new[] { new Vector2(-26, -36), new Vector2(-17, -52), new Vector2(1, -60) },
            new[] { Camp.pos, BeachDir * 95 },
            new[] { new Vector2(-4, -40), new Vector2(17, -51), new Vector2(31, -62), P(Observatory, 0, -5.4f) },
            new[] { P(Cabin, 0, 6.2f), new Vector2(-55, 31), new Vector2(-71, 31), WreckDir * 97 },
            new[] { new Vector2(-25, -14), new Vector2(-42, -13), P(Temple, 0, 10.4f) },
            new[] { P(Temple, 0, 10.4f), new Vector2(-56, -35), new Vector2(-43, -55) },
            new[] { new Vector2(4, 28), new Vector2(15, 48), new Vector2(26, 64), P(Treehouse, 0, 4.2f) },
        };

        /// <summary>The zip line: from under the eaves of the lookout tower down to a post beside the ruined shrine.</summary>
        public static Vector3 ZipTop => Tower.World(new Vector3(-1.9f, 8.33f, 1.24f)); public static Vector2 ZipFoot => new Vector2(67.2f, 2.0f);
        public static float ZipDistance(Vector2 p) { Vector2 a = new Vector2(ZipTop.x, ZipTop.z), d = ZipFoot - a; return Vector2.Distance(p, a + d * Mathf.Clamp01(Vector2.Dot(p - a, d) / d.sqrMagnitude)); }

        // ------------------------------------------------------------ the coast
        static float Noise(float x, float z, float f, float o) => Mathf.PerlinNoise(x * f + 100 + o, z * f + 100 - o) - .5f;
        static float Smooth(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, x));
        static float Facing(Vector2 d, Vector2 to, float degrees) => 1 - Smooth(0, degrees, Vector2.Angle(d, to));
        static Vector2 Dir(Vector2 p) => p.sqrMagnitude > .01f ? p.normalized : Vector2.up;

        /// <summary>Metres out to sea; negative on land, zero at the waterline.</summary>
        public static float Coast(Vector2 p)
        {
            float r = p.magnitude; if (r < 45) return -30; var d = Dir(p); float x = d.x * Round, z = d.y * Round;
            return r - (Round + Noise(x, z, .036f, 3) * 17 + Noise(x, z, .13f, 13) * 4 + 12 * Facing(d, HeadDir, 24) + 5 * Facing(d, BeachDir, 40));
        }
        /// <summary>How far the sand reaches inland: broad at the beach, narrow under the lighthouse.</summary>
        public static float Sand(Vector2 p) { var d = Dir(p); return 6.5f + 11 * Facing(d, BeachDir, 36) - 3.2f * Facing(d, HeadDir, 26) + Noise(d.x * Round, d.y * Round, .11f, 41) * 3; }

        static readonly Vector4[] islets = { new(156, 82, 16, 3.8f), new(-163, -58, 18, 4.8f), new(92, -154, 15, 3.4f), new(-132, 137, 13, 3.0f) };   // x, z, radius, height
        public static Vector4[] Islets => islets;

        static float height0(Vector2 p)
        {
            float x = p.x, z = p.y, h = Noise(x, z, .030f, 0) * 3.4f + Noise(x, z, .09f, 17) * .9f + Noise(x, z, .31f, 31) * .16f + .4f;
            if (h < .1f) h = .1f - .35f * (1 - Mathf.Exp((h - .1f) / .35f));                              // no hollows below sea level
            foreach (var pad in Pads) h = Mathf.Lerp(h, pad.height, 1 - Smooth(pad.inner, pad.outer, Vector2.Distance(p, pad.pos)));
            float pd = Vector2.Distance(p, Pond) + Noise(x, z, .22f, 5) * 2.4f; return h - (1 - Smooth(PondRadius * .25f, PondRadius * 1.35f, pd)) * 2.3f;
        }

        public static float Height(float x, float z)
        {
            var p = new Vector2(x, z); float c = Coast(p), h = c > 20 ? 0 : height0(p);
            if (c > -29)
            {
                float w = Sand(p), sea = c < 0 ? WaterLevel - c / w * 1.15f : WaterLevel - Mathf.Min(c, 9) * .115f - Mathf.Pow(Mathf.Max(0, c - 9), 1.15f) * .17f; h = Mathf.Lerp(h, Mathf.Max(sea, -8) + Noise(x, z, .4f, 60) * .10f, Smooth(-w - 7, -w * .5f, c));
                if (c > 1) { float reef = 1 - Smooth(7, 15, Vector2.Distance(p, Wreck)); if (reef > 0) h = Mathf.Max(h, Mathf.Lerp(h, WaterLevel - .95f + Noise(x, z, .35f, 12) * .5f, reef)); }
                if (c > 12) foreach (var i in islets) { float t = 1 - Vector2.Distance(p, new Vector2(i.x, i.y)) / i.z; if (t > 0) h = Mathf.Max(h, Mathf.Lerp(-8, WaterLevel + i.w, Smooth(0, .75f, t)) + Noise(x, z, .13f, 7) * 2.2f * t); }
            }
            h -= .07f * (1 - Smooth(.5f, 1.5f, PathDistance(p))); foreach (var f in Stairways) { float k = 1 - Smooth(f.width * .5f + .25f, f.width * .5f + 1.7f, f.Off(p, out float t)); if (k > 0) h = Mathf.Lerp(h, f.At(t) - .13f, k); } return h;
        }

        // ------------------------------------------------------------ stone stairways, up to everything that stands on a hill
        /// <summary>A straight flight of steps on a slope. The ground under it is levelled to match.</summary>
        public class Stairway
        {
            public Vector2 top, foot; public float width, high, low; public float Length => Vector2.Distance(top, foot); public Vector2 Up => (top - foot).normalized; public int Steps => Mathf.Max(3, Mathf.RoundToInt((high - low) / .172f));
            /// <summary>0 = foot, 1 = top.</summary>
            public float At(float t) => Mathf.Lerp(low, high, t); public float Off(Vector2 p, out float t) { var d = top - foot; t = Mathf.Clamp01(Vector2.Dot(p - foot, d) / d.sqrMagnitude); return Vector2.Distance(p, foot + d * t); }
        }
        static Stairway[] stairways; public static Stairway[] Stairways => stairways ??= new[] { Flight(Tower, P(Tower, -3.05f, 3.6f), new Vector2(29, 24), 2.4f), Flight(Observatory, P(Observatory, 0, -5.4f), new Vector2(66, -43), 2.4f), Flight(Observatory, P(Observatory, 0, -5.4f), new Vector2(31, -62), 2.2f), Flight(Lighthouse, P(Lighthouse, 0, 9.2f), new Vector2(-15, 82), 2.4f) };
        /// <summary>From where a path meets the level ground round a building, down along the path until the slope runs out.</summary>
        static Stairway Flight(Pad pad, Vector2 door, Vector2 from, float width)
        {
            Vector2 d = (from - door).normalized; float a = 0, far = Vector2.Distance(from, door); while (a < far && Vector2.Distance(door + d * a, pad.pos) < pad.inner + .8f) a += .1f; float b = a + 2; while (b < far + 6 && Vector2.Distance(door + d * b, pad.pos) < pad.outer - 2.5f) b += .1f; var s = new Stairway { top = door + d * a, foot = door + d * b, width = width }; s.high = height0(s.top); s.low = Mathf.Max(height0(s.foot), WaterLevel + .5f); return s;
        }

        // ------------------------------------------------------------ places to hide
        static readonly Vector3[] thickets = { new(-24, 46, 16), new(22, 58, 13), new(66, 24, 15), new(66, -26, 12), new(-60, -48, 14), new(28, -84, 13), new(-74, 48, 15), new(-46, -8, 11), new(12, -52, 10), new(-52, 70, 14) };
        /// <summary>0 in open forest, 1 in the middle of a thicket, where the trees stand close together.</summary>
        public static float Thicket(Vector2 p) { float b = 0; foreach (var t in thickets) b = Mathf.Max(b, 1 - Smooth(t.z * .55f, t.z, Vector2.Distance(p, new Vector2(t.x, t.y)) + Noise(p.x, p.y, .16f, 23) * 6)); return b; }
        /// <summary>How much of a tall grass meadow this is, from 0 to 1. A monkey that keeps low in one can hardly be seen.</summary>
        public static float Tall(Vector3 w) => Tall(new Vector2(w.x, w.z));
        public static float Tall(Vector2 p)
        {
            float n = Mathf.PerlinNoise(p.x * .052f + 231, p.y * .052f + 187) + Noise(p.x, p.y, .21f, 77) * .14f + Thicket(p) * .06f, k = Smooth(.575f, .635f, n); if (k <= 0) return 0; float c = Coast(p); if (c > -9) return 0; k *= Smooth(1.5f, 4, -c - Sand(p)); if (k <= 0) return 0;
            return k * Smooth(1.3f, 2.3f, PathDistance(p)) * Smooth(1.2f, 2.6f, PadDistance(p)) * Smooth(.5f, 2, PondDistance(p));
        }

        public static Vector3 Ground(float x, float z) => new Vector3(x, Height(x, z), z);
        public static Vector3 Normal(float x, float z) => new Vector3(Height(x - .4f, z) - Height(x + .4f, z), .8f, Height(x, z - .4f) - Height(x, z + .4f)).normalized;

        public static float PathDistance(Vector2 p)
        {
            float best = 99;
            foreach (var path in Paths)
                for (int i = 0; i + 1 < path.Length; i++)
                {
                    Vector2 a = path[i], d = path[i + 1] - a; float t = Mathf.Clamp01(Vector2.Dot(p - a, d) / d.sqrMagnitude);
                    best = Mathf.Min(best, Vector2.Distance(p, a + d * t));
                }
            return best + Noise(p.x, p.y, .5f, 9) * .7f;
        }

        /// <summary>Height of the swell above the still water, the same sum the water shader does: boats, buoys and swimmers ride on it.</summary>
        public static float Swell(Vector2 q) { float t = Time.timeSinceLevelLoad, c = Coast(q); if (c < -6) return 0; float open = Mathf.Clamp01((c - 2) / 26); return (Mathf.Sin(q.x * .090f + q.y * .052f + t * .80f) * .17f + Mathf.Sin(q.x * -.054f + q.y * .130f + t * 1.10f) * .10f) * open + Mathf.Sin(t * .62f + q.x * .03f) * .045f * (1 - open); }
        public static float Surface(Vector3 p) => WaterLevel + Swell(new Vector2(p.x, p.z));
        /// <summary>Metres of water over the ground here; zero or less on dry land.</summary>
        public static float Depth(Vector3 p) => WaterLevel - Height(p.x, p.z);

        /// <summary>Distance to the nearest building pad edge; negative inside.</summary>
        public static float PadDistance(Vector2 p) { float b = 99; foreach (var pad in Pads) b = Mathf.Min(b, Vector2.Distance(p, pad.pos) - pad.inner); return b; }
        public static float PondDistance(Vector2 p) => Vector2.Distance(p, Pond) - PondRadius;

        /// <summary>A ship ran onto the reef here. The only way to it is through the water.</summary>
        public static Vector2 Wreck { get { if (wreck is { } w) return w; float r = 85; while (r < 155 && Coast(WreckDir * r) < 14) r += .1f; wreck = WreckDir * r; return wreck.Value; } } static Vector2? wreck;

        // ------------------------------------------------------------ the jetty
        public const float JettyTop = WaterLevel + .66f, JettyLength = 11f; static Vector2? jetty;
        /// <summary>Where the jetty leaves the sand: the point where the beach is level with its deck.</summary>
        public static Vector2 JettyStart { get { if (jetty is { } j) return j; float r = 74; while (r < 140 && (Coast(JettyDir * r) < -Sand(JettyDir * r) || Height(JettyDir.x * r, JettyDir.y * r) > JettyTop - .06f)) r += .1f; jetty = JettyDir * r; return jetty.Value; } }
        public static float JettyYaw => Mathf.Atan2(JettyDir.x, JettyDir.y) * Mathf.Rad2Deg;
        /// <summary>x = metres to the right of its middle line, y = metres along it.</summary>
        public static Vector2 OnJetty(Vector2 p) { var d = p - JettyStart; return new Vector2(d.x * JettyDir.y - d.y * JettyDir.x, Vector2.Dot(d, JettyDir)); }

        /// <summary>Characters may wade and swim out a little way, or walk out along the jetty.</summary>
        public static Vector3 KeepInside(Vector3 p)
        {
            var f = new Vector2(p.x, p.z); float over = Coast(f) - Wade; if (over <= 0) return p; var j = OnJetty(f);
            if (Mathf.Abs(j.x) < 1.9f && p.y > JettyTop - .4f) { float x = Mathf.Clamp(j.x, -.88f, .88f), y = Mathf.Min(j.y, JettyLength - .35f); f = JettyStart + JettyDir * y + new Vector2(JettyDir.y, -JettyDir.x) * x; }
            else f -= Dir(f) * over;
            return new Vector3(f.x, p.y, f.y);
        }
    }
}
