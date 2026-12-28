using UnityEngine;

namespace WildGuess
{
    /// <summary>
    /// How a person walks and runs. The foot lands on the heel, rolls over the ball and leaves with the toes; while it stands it does not slide.
    /// The pelvis rises over the standing leg, shifts to its side, turns and tips; the shoulders turn against it and the arms swing with them.
    /// Everything is in the hunter's own space, in metres and degrees, with +z forward. Joint sizes: ArtSource/hunter.py.
    /// </summary>
    public class HunterGait
    {
        public struct Foot { public Vector3 at; public float pitch; /// <summary>1 while it carries weight, 0 in the air.</summary>
            public float load; }
        public Foot Left, Right; /// <summary>How far the pelvis moves from its place at rest, and how it turns.</summary>
        public Vector3 Pelvis; public Vector3 PelvisTurn; /// <summary>Turn, lean and tip of the ribcage.</summary>
        public Vector3 ChestTurn; /// <summary>Which way the legs point, in degrees from the way the body faces.</summary>
        public float Facing { get; private set; } public float Phase { get; private set; } /// <summary>0 walking, 1 running.</summary>
        public float Run { get; private set; } /// <summary>0 standing, 1 in full stride.</summary>
        public float Amount { get; private set; } /// <summary>Where the arms are in their swing: +1 right arm in front, -1 left arm in front.</summary>
        public float Swing => Mathf.Cos(Phase * Mathf.PI * 2) * Amount;

        const float Heel = .055f, Ball = .14f, Toe = .20f, Ankle = .10f;
        static float RunShare(float v) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(2.7f, 4.4f, v));
        /// <summary>Metres covered by two steps at this speed.</summary>
        public static float Stride(float v) => Mathf.Lerp(Mathf.Clamp(.66f + .43f * v, .7f, 1.72f), 1.05f + .45f * v, RunShare(v));

        // foot angle to the ground through one cycle, toes down positive; 0 is the moment it lands
        static readonly Curve WalkPitch = new((0, -21), (.07f, -4), (.12f, 0), (.34f, 1), (.46f, 14), (.60f, 60), (.70f, 52), (.83f, 4), (.93f, -17)), RunPitch = new((0, -7), (.05f, 0), (.13f, 2), (.21f, 26), (.29f, 58), (.42f, 86), (.60f, 66), (.78f, 16), (.92f, -9));
        const float WalkDuty = .60f, RunDuty = .29f;

        /// <summary>A periodic curve through given points that never overshoots them.</summary>
        class Curve
        {
            readonly float[] t, v, m; readonly int n;
            public Curve(params (float t, float v)[] k)
            {
                n = k.Length; t = new float[n + 1]; v = new float[n + 1]; m = new float[n + 1]; for (int i = 0; i <= n; i++) { t[i] = k[i % n].t + (i == n ? 1 : 0); v[i] = k[i % n].v; }
                for (int i = 0; i <= n; i++) { int a = i % n, p = (a + n - 1) % n; float h0 = t[p + 1] - t[p], h1 = t[a + 1] - t[a], d0 = (v[p + 1] - v[p]) / h0, d1 = (v[a + 1] - v[a]) / h1; m[i] = d0 * d1 <= 0 ? 0 : (h0 + h1) * 3 / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1); }
            }
            public float At(float x) { x = Mathf.Repeat(x, 1); if (x < t[0]) x += 1; int i = 0; while (i < n - 1 && x >= t[i + 1]) i++; float h = t[i + 1] - t[i]; return Hermite(v[i], m[i] * h, v[i + 1], m[i + 1] * h, (x - t[i]) / h); }
        }
        static float Hermite(float a, float ma, float b, float mb, float w) { float w2 = w * w, w3 = w2 * w; return (2 * w3 - 3 * w2 + 1) * a + (w3 - 2 * w2 + w) * ma + (3 * w2 - 2 * w3) * b + (w3 - w2) * mb; }

        /// <summary>The ankle while the foot stands: the sole stays where it is on the ground and rolls over heel and ball.</summary>
        static Vector2 Stand(float q, float lead, float stride, float pitch)
        {
            float z = lead - stride * q, a = pitch * Mathf.Deg2Rad, s = Mathf.Sin(a), c = Mathf.Cos(a); float o = pitch < 0 ? Heel : -Ball, at = pitch < 0 ? -Heel : Ball; return new Vector2(z + at + o * c + Ankle * s, -o * s + Ankle * c);
        }
        /// <summary>Ankle forward and up, and the pitch, anywhere in the cycle.</summary>
        static Vector3 Step(float q, bool run, float stride)
        {
            float duty = run ? RunDuty : WalkDuty, lead = duty * stride * (run ? .30f : .385f); var c = run ? RunPitch : WalkPitch; float p = c.At(q); if (q <= duty) { var g = Stand(q, lead, stride, p); return new Vector3(g.x, g.y, p); }
            const float e = .004f; float w = (q - duty) / (1 - duty), len = 1 - duty; Vector2 a = Stand(duty, lead, stride, c.At(duty)), a1 = Stand(duty - e, lead, stride, c.At(duty - e)), b = Stand(0, lead, stride, c.At(0)), b1 = Stand(e, lead, stride, c.At(e)); Vector2 ma = (a - a1) / e * len, mb = (b1 - b) / e * len;
            float soft = run ? .55f : .8f, z = Hermite(a.x, ma.x * soft, b.x, mb.x * soft, w), y = Hermite(a.y, Mathf.Min(ma.y, .5f), b.y, Mathf.Max(mb.y, -.35f), w) + (run ? .30f * 3.08f * Mathf.Pow(w, 1.05f) * Mathf.Pow(1 - w, 1.55f) : 0);
            float r = p * Mathf.Deg2Rad, low = Mathf.Max(Toe * Mathf.Sin(r) + Ankle * Mathf.Cos(r), -Heel * Mathf.Sin(r) + Ankle * Mathf.Cos(r)) + .018f * Mathf.Sin(w * Mathf.PI), d = low - y; y += .5f * (d + Mathf.Sqrt(d * d + .0002f));       // the toes clear the ground, only just
            return new Vector3(z, y, p);
        }

        float yawTo, planted, turning = 1, turnFrom, still, speedNow; int first; Vector3 dir = Vector3.forward;

        /// <summary>v: speed in the hunter's own space. yaw: which way the body faces in the world.</summary>
        public void Tick(Vector3 v, float yaw, bool ground, float dt)
        {
            v.y = 0; float sp = v.magnitude; speedNow = Mathf.Lerp(speedNow, sp, 1 - Mathf.Exp(-12 * dt)); float want = Mathf.Clamp01(sp / .7f); Amount = Mathf.MoveTowards(Amount, want, dt * (want > Amount ? 6 : 3.6f)); Run = RunShare(speedNow); float amp = Mathf.SmoothStep(0, 1, Amount);
            if (sp > .15f) dir = Vector3.Slerp(dir, v / sp, 1 - Mathf.Exp(-11 * dt)); dir.y = 0; dir.Normalize(); if (Amount < .05f) Phase = first == 0 ? .52f : .02f; float stride = Stride(speedNow); Phase = Mathf.Repeat(Phase + sp / stride * dt, 1); if (sp > .15f) { still = 0; first = Phase < .5f ? 0 : 1; }

            // the legs turn towards the way they go; going backwards they face forwards and step back
            float go = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg; if (Mathf.Abs(go) > 105) go -= 180 * Mathf.Sign(go); go = Mathf.Clamp(go * .72f, -52, 52); yawTo = Mathf.Lerp(yawTo, go, 1 - Mathf.Exp(-9 * dt));
            // standing: the feet stay put while the body turns, and catch up with a step once it has turned far
            if (Amount > .15f) { planted = yaw + yawTo; turning = 1; } else { still += dt; float off = Mathf.DeltaAngle(yaw, planted); if (turning >= 1 && (Mathf.Abs(off) > 38 || still > 1.6f && Mathf.Abs(off) > 14)) { turning = 0; turnFrom = planted; first ^= 1; } if (turning < 1) { turning = Mathf.Min(1, turning + dt / .42f); planted = Mathf.LerpAngle(turnFrom, yaw + Mathf.Sign(-off) * 4, Mathf.SmoothStep(0, 1, turning)); } off = Mathf.Clamp(Mathf.DeltaAngle(yaw, planted), -62, 62); planted = yaw + off; }
            float stand = Mathf.DeltaAngle(yaw, planted); Facing = Mathf.LerpAngle(stand, yawTo, amp); var turn = Quaternion.Euler(0, Facing, 0); var way = Quaternion.Inverse(turn) * dir; float ahead = way.z, side = Mathf.Abs(way.x);

            Foot One(float off, float s)
            {
                float q = Mathf.Repeat(Phase + off, 1); Vector3 w = Step(q, false, Mathf.Min(stride, 1.75f)), r = Run > .001f ? Step(q, true, Mathf.Max(stride, 2.1f)) : w; var k = Vector3.Lerp(w, r, Run); float roll = ahead >= 0 ? Mathf.Lerp(.35f, 1, ahead) : -.30f, pitch = k.z * roll, load = Mathf.Lerp(q < WalkDuty ? 1 : 0, q < RunDuty ? 1 : 0, Run);
                float wide = Mathf.Lerp(.066f, .040f, Run) + side * .035f; var go = new Vector3(s * wide, k.y, 0) + way * k.x; go.y = Mathf.Lerp(Mathf.Min(k.y, .17f), k.y, Mathf.Clamp01(Mathf.Abs(ahead) * 1.4f)); if (side > .4f) go.x = s > 0 ? Mathf.Max(go.x, -.03f) : Mathf.Min(go.x, .03f);        // sideways one foot closes up to the other instead of passing through it
                var idle = new Vector3(s * .112f, Ankle, s > 0 ? -.03f : .035f); if (turning < 1) { float u = Mathf.Clamp01(turning * 2 - (s > 0 == (first == 0) ? 0 : 1)); idle.y += Mathf.Sin(u * Mathf.PI) * .055f; pitch += Mathf.Sin(u * Mathf.PI) * 16 * (1 - amp); }
                var at = Vector3.Lerp(idle, go, amp); at.y += Mathf.Sin(amp * Mathf.PI) * .02f * (1 - load); return new Foot { at = turn * at, pitch = pitch * amp + (turning < 1 ? pitch * (1 - amp) : 0), load = Mathf.Lerp(1, load, amp) };
            }
            Left = One(0, -1); Right = One(.5f, 1);

            // pelvis and ribcage
            float c1(float at) => Mathf.Cos((Phase - at) * Mathf.PI * 2); float c2(float at) => Mathf.Cos((Phase - at) * Mathf.PI * 4); float t = Time.time; float walk = 1 - Run, calm = 1 - amp, shift = Mathf.Sin(t * .55f) * .014f * calm;
            Pelvis = new Vector3(-Mathf.Lerp(.024f, .012f, Run) * c1(.30f) * amp + shift, Mathf.Lerp(-.012f, -.030f, amp) - .030f * Run * amp + (.020f * walk * c2(.31f) - .036f * Run * c2(.13f)) * amp + Mathf.Sin(t * 1.7f) * .002f, (-.008f + .010f * c2(.06f)) * amp); Pelvis = Quaternion.Euler(0, Facing * amp, 0) * Pelvis;
            PelvisTurn = new Vector3((1.5f + Run * 7) * amp * Mathf.Max(ahead, -.4f) + 1.2f * c2(.05f) * amp, Mathf.Lerp(8, 9, Run) * c1(.02f) * amp, -Mathf.Lerp(4.2f, 5.5f, Run) * c1(.14f) * amp - shift * 90);
            ChestTurn = new Vector3((3 + Run * 8.5f) * amp * Mathf.Max(ahead, -.5f) - 1.0f * c2(.02f) * amp, -Mathf.Lerp(6.5f, 11, Run) * c1(.04f) * amp, (Mathf.Lerp(1.6f, 2.4f, Run) * c1(.16f) + way.x * -2.5f) * amp + shift * 55); if (!ground) { Pelvis.x *= .3f; PelvisTurn.y *= .4f; }
        }
    }
}
