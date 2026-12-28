using UnityEngine;

namespace WildGuess
{
    /// <summary>
    /// Animates a monkey from what it is doing: gait on the ground, hand over hand on bark, swinging from branches.
    /// Runs the same on every client for players and NPCs, so the animation never gives anyone away.
    /// </summary>
    [DefaultExecutionOrder(50)]
    public class MonkeyAnimator : MonoBehaviour
    {
        struct Pose { public Vector3 hips, hL, hR, fL, fR, fingers; public Quaternion hipsR, chestR, headR; public float elbow, tailLift, tailCurl, grip, footPitch; }

        public Transform visual; public MonkeyAvatar avatar;
        PoseRig rig; PoseRig.Bone hips, spine, chest, neck, head, eyes, aL, aR, eL, eR, hL, hR, tL, tR, sL, sR, fL, fR; readonly PoseRig.Bone[] tail = new PoseRig.Bone[6];
        Pose from, now; MoveMode mode; float blend = 1, phase, idle, seed, legLag, legVel, yawLag, lastYaw, speed, climbPhase, blink, act, pant, full; Emote acting; Vector3 lastPos, vel; Vector3 groundN = Vector3.up;
        static readonly Vector3 FingL = new Vector3(-.75f, -.65f, .1f).normalized, PalmL = new Vector3(.65f, -.75f, 0).normalized;

        void Start()
        {
            rig = new PoseRig(visual); hips = rig["hips"]; spine = rig["spine"]; chest = rig["chest"]; neck = rig["neck"]; head = rig["head"]; eyes = rig["eyes"];
            aL = rig["arm.L"]; aR = rig["arm.R"]; eL = rig["fore.L"]; eR = rig["fore.R"]; hL = rig["hand.L"]; hR = rig["hand.R"]; tL = rig["thigh.L"]; tR = rig["thigh.R"]; sL = rig["shin.L"]; sR = rig["shin.R"]; fL = rig["foot.L"]; fR = rig["foot.R"];
            for (int i = 0; i < 6; i++) tail[i] = rig["tail" + i]; var tip = new GameObject("Tail tip").transform; tip.SetParent(tail[5].t, false); tip.position = tail[5].t.position + (tail[5].t.position - tail[4].t.position) * 1.05f; avatar.TailTip = tip; var palm = new GameObject("Palm").transform; palm.SetParent(hR.t, false); palm.position = hR.t.position + (hR.t.position - eR.t.position).normalized * .055f; avatar.Palm = palm; seed = Mathf.Repeat(transform.position.x * 3.7f + transform.position.z * 9.1f + GetInstanceID() * .01f, 100); lastPos = transform.position; now = from = Sit(0);
        }

        static Vector3 V(float x, float y, float z) => new(x, y, z);
        static Quaternion Pitch(float a) => Quaternion.AngleAxis(a, Vector3.right);

        void LateUpdate()
        {
            float dt = Time.deltaTime; if (dt <= 0 || rig == null) return; if (avatar && avatar.Hunt.Body) { avatar.Posed(); return; } var m = avatar ? avatar.Mode : MoveMode.Ground; float t = Time.time + seed;
            var v = (transform.position - lastPos) / dt; lastPos = transform.position; if (v.magnitude > 30) v = vel; vel = Vector3.Lerp(vel, v, 1 - Mathf.Exp(-14 * dt));
            float yaw = transform.eulerAngles.y; yawLag = Mathf.Lerp(yawLag, Mathf.DeltaAngle(lastYaw, yaw) / dt, 1 - Mathf.Exp(-6 * dt)); lastYaw = yaw;
            if (m != mode) { from = now; blend = 0; mode = m; idle = 0; } blend = Mathf.MoveTowards(blend, 1, dt / (m == MoveMode.Hang ? .16f : .22f));
            var lv = transform.InverseTransformDirection(vel); Pose p;
            switch (m)
            {
                case MoveMode.Climb: case MoveMode.Vault: p = Climb(lv, dt); break;
                case MoveMode.Swim: p = Paddle(lv, dt); break;
                case MoveMode.Hang: case MoveMode.Zip: p = Hang(lv, dt); break;
                case MoveMode.Air: p = Air(lv); break;
                case MoveMode.Downed: p = Down(); break;
                default: p = Walk(lv, m == MoveMode.Branch, t, dt); break;
            }
            var e = avatar ? avatar.Emote : Emote.None; act = Mathf.MoveTowards(act, e != Emote.None ? 1 : 0, dt * (e == Emote.Flip ? 12 : 6)); if (e != Emote.None) acting = e; if (act > 0) p = acting == Emote.Throw ? Throwing(p) : m is MoveMode.Ground or MoveMode.Branch ? Mix(p, Acting(p), Mathf.SmoothStep(0, 1, act)) : acting == Emote.Laugh ? Shaking(p) : p;
            full = Mathf.MoveTowards(full, avatar && avatar.Dung && m is MoveMode.Ground or MoveMode.Branch && e == Emote.None ? 1 : 0, dt * 5); if (full > 0) { float w = Mathf.SmoothStep(0, 1, full); p.hR = Vector3.Lerp(p.hR, p.hips + V(.19f, .20f, .27f), w); }          // walks on three legs, carefully
            pant = Mathf.MoveTowards(pant, avatar && avatar.Worn ? 1 : 0, dt * 1.4f); if (pant > 0 && m is MoveMode.Ground or MoveMode.Branch or MoveMode.Hang or MoveMode.Climb) p = Panting(p, t, m);
            if (avatar) { float since = Time.time - avatar.Hunt.StruckAt; if (since < .55f) { var d = transform.InverseTransformDirection(avatar.Hunt.StruckDir); var q = Quaternion.AngleAxis(26 * Mathf.Sin(Mathf.Sqrt(since / .55f) * Mathf.PI), V(d.z, 0, -d.x + .01f).normalized); p.chestR = q * p.chestR; p.headR = q * p.headR; p.hips.y -= .03f * Mathf.Sin(since / .55f * Mathf.PI); } if (avatar.Hunt.Wounded && m == MoveMode.Ground && speed > .2f) { float limp = Mathf.Max(0, Mathf.Sin(phase * Mathf.PI * 2)); p.hips.y -= .035f * limp; p.headR *= Pitch(10 * limp); p.chestR *= Quaternion.Euler(0, 0, -9 * limp); } }
            float k = Mathf.SmoothStep(0, 1, blend); now = k >= 1 ? p : Mix(from, p, k); Write(now, m, t, dt); if (avatar) avatar.Posed();
        }

        /// <summary>Out of breath: the chest heaves, the head sinks and the tail hangs.</summary>
        Pose Panting(Pose p, float t, MoveMode m)
        {
            float b = Mathf.Sin(t * Mathf.PI * 2 / .92f), k = Mathf.SmoothStep(0, 1, pant); bool calm = m is MoveMode.Ground or MoveMode.Branch; p.hips.y += (b * .010f - (calm ? .012f : 0)) * k; p.chestR *= Pitch((b * 6 + (calm ? 5 : 0)) * k); p.headR *= Pitch((calm ? 13 - b * 6 : -b * 6) * k); p.tailLift -= 14 * k; return p;
        }

        // ------------------------------------------------------------ poses, in metres from the feet; +z is forward
        Pose Sit(float t)
        {
            var p = new Pose { hips = V(0, .185f, -.10f), hipsR = Pitch(14), chestR = Pitch(20), headR = Pitch(4), hL = V(-.13f, .27f, .13f), hR = V(.13f, .27f, .13f), fL = V(-.15f, .055f, .13f), fR = V(.15f, .055f, .13f), fingers = V(0, -.5f, 1), elbow = .5f, tailLift = -18, tailCurl = 20 };
            p.hips.y += Mathf.Sin(t * 2.1f) * .004f; float act = Mathf.PerlinNoise(t * .11f, seed); float w = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.60f, .66f, act)), e = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.40f, .34f, act));
            p.hR = Vector3.Lerp(p.hR, V(.20f, .62f + Mathf.Sin(t * 17) * .025f, .06f), w); p.chestR = Quaternion.Slerp(p.chestR, Pitch(16) * Quaternion.Euler(0, 0, 12), w);          // scratching
            p.hL = Vector3.Lerp(p.hL, V(-.045f, .50f + Mathf.Sin(t * 9) * .015f, .23f), e); p.hR = Vector3.Lerp(p.hR, V(.045f, .50f + Mathf.Sin(t * 9) * .015f, .23f), e);             // nibbling
            return p;
        }

        Pose Walk(Vector3 lv, bool branch, float t, float dt)
        {
            float sp = new Vector2(lv.x, lv.z).magnitude; speed = Mathf.Lerp(speed, sp, 1 - Mathf.Exp(-10 * dt)); idle = speed < .15f ? idle + dt : 0; float run = Mathf.InverseLerp(2.6f, 5.2f, speed), stride = Mathf.Lerp(.72f, 1.75f, run); phase += speed / stride * dt;
            float duty = Mathf.Lerp(.62f, .40f, run), S = Mathf.Min(stride * duty * .5f, .30f), lift = Mathf.Lerp(.06f, .16f, run) * Mathf.Clamp01(speed * 2), amp = Mathf.Clamp01(speed / .5f), w = branch ? .055f : .135f;
            Vector3 L(float off, float x, float z, float y) { float q = Mathf.Repeat(phase + off, 1); if (q < duty) return V(x, y, z + Mathf.Lerp(S, -S, q / duty) * amp); q = (q - duty) / (1 - duty); return V(x, y + Mathf.Sin(q * Mathf.PI) * lift, z + Mathf.Lerp(-S, S, q * q * (3 - 2 * q)) * amp); }
            float bounce = Mathf.Sin(phase * Mathf.PI * 2 * (run > .5f ? 1 : 2)) * Mathf.Lerp(.010f, .055f, run) * amp, flex = Mathf.Sin(phase * Mathf.PI * 2 + .6f) * 15 * run;
            var p = new Pose
            {
                hips = V(0, .365f + bounce, -.16f), hipsR = Pitch(56 + flex) * Quaternion.Euler(0, 0, Mathf.Sin(phase * Mathf.PI * 2) * 4 * amp * (1 - run)), chestR = Pitch(60 - flex), headR = Pitch(10 + flex * .3f),
                hL = L(0, -w, .15f, .055f), hR = L(Mathf.Lerp(.5f, .13f, run), w, .15f, .055f), fR = L(Mathf.Lerp(.02f, .52f, run), w * .95f, -.15f, .055f), fL = L(Mathf.Lerp(.52f, .64f, run), -w * .95f, -.15f, .055f), fingers = V(0, -.18f, 1), elbow = .25f, tailLift = Mathf.Lerp(8, 26, run), tailCurl = Mathf.Lerp(16, 6, run)
            };
            float sit = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.25f, .7f, idle)); if (sit > 0) p = Mix(p, Sit(t), sit); return p;
        }

        Pose Climb(Vector3 lv, float dt)
        {
            float r = .35f; if (avatar.Tree) avatar.Tree.Trunk(Mathf.Max(0, transform.position.y - avatar.Tree.BasePos.y), out _, out r, out _); climbPhase += (lv.y + Mathf.Abs(lv.x) * .8f) / .58f * dt;
            float a = Mathf.Sin(climbPhase * Mathf.PI * 2), o = Mathf.Max(0, Mathf.Cos(climbPhase * Mathf.PI * 2)), q = Mathf.Max(0, -Mathf.Cos(climbPhase * Mathf.PI * 2)), mv = Mathf.Clamp01(lv.magnitude); float z(float x) => .14f + r - Mathf.Sqrt(Mathf.Max(0, r * r - x * x));
            return new Pose
            {
                hips = V(a * .015f, .36f, -.045f), hipsR = Pitch(-4) * Quaternion.Euler(0, 0, a * 5), chestR = Pitch(10) * Quaternion.Euler(0, 0, -a * 7), headR = Pitch(-18), hL = V(-.15f, .95f + a * .14f, z(.15f) - o * .06f * mv), hR = V(.15f, .95f - a * .14f, z(.15f) - q * .06f * mv),
                fL = V(-.12f, .20f - a * .11f, z(.12f) - q * .05f * mv), fR = V(.12f, .20f + a * .11f, z(.12f) - o * .05f * mv), fingers = V(0, 1, .25f), elbow = 1, tailLift = -30, tailCurl = 14, footPitch = -62
            };
        }

        Pose Hang(Vector3 lv, float dt)
        {
            climbPhase += lv.x / .5f * dt; float a = Mathf.Sin(climbPhase * Mathf.PI * 2) * Mathf.Clamp01(Mathf.Abs(lv.x) * 2) * .09f, y = MonkeyMotor.Reach - .085f; legVel += ((-lv.z * .055f - legLag) * 70 - legVel * 9) * dt; legLag = Mathf.Clamp(legLag + legVel * dt, -.22f, .24f);
            return new Pose
            {
                hips = V(0, .415f, -.02f + legLag * .25f), hipsR = Pitch(-legLag * 95), chestR = Pitch(legLag * 25), headR = Pitch(-6), hL = V(-.11f + a, y, 0), hR = V(.11f + a * -1, y, 0), fL = V(-.085f, .115f + Mathf.Abs(legLag) * .3f, -.05f + legLag * 1.35f), fR = V(.085f, .135f + Mathf.Abs(legLag) * .3f, .02f + legLag * 1.2f),
                fingers = V(0, .75f, .65f), elbow = .7f, tailLift = -46 - legLag * 90, tailCurl = 13, grip = 1, footPitch = 38
            };
        }

        Pose Air(Vector3 lv)
        {
            float up = Mathf.Clamp(lv.y * .1f, -1, 1); return new Pose { hips = V(0, .44f, -.04f), hipsR = Pitch(24 - up * 14), chestR = Pitch(14 - up * 10), headR = Pitch(-8), hL = V(-.20f, 1.02f + up * .08f, .27f), hR = V(.20f, 1.02f + up * .08f, .27f), fL = V(-.13f, .20f - up * .08f, -.14f), fR = V(.13f, .16f - up * .08f, -.20f), fingers = V(0, .7f, .7f), elbow = .8f, tailLift = 20 + up * 26, tailCurl = 10, footPitch = 40 };
        }

        /// <summary>Dog paddle: chin up, all fours working under the surface. The surface is .38 above the feet.</summary>
        Pose Paddle(Vector3 lv, float dt)
        {
            float sp = Mathf.Clamp01(new Vector2(lv.x, lv.z).magnitude / 2); climbPhase += dt * (.8f + sp * 1.1f); float a = climbPhase * Mathf.PI * 2, b = Mathf.Sin(a * .5f) * .012f; Vector3 Hand(float side, float q) => V(side * .12f, .20f + Mathf.Sin(q) * .09f, .20f + Mathf.Cos(q) * .13f * (.4f + sp * .6f)); Vector3 Foot(float side, float q) => V(side * .10f, .06f + Mathf.Sin(q) * .06f, -.34f + Mathf.Cos(q) * .10f);
            return new Pose { hips = V(0, .22f + b, -.18f), hipsR = Quaternion.Euler(72, 0, Mathf.Sin(a) * 6), chestR = Quaternion.Euler(58, 0, -Mathf.Sin(a) * 6), headR = Pitch(-6), hL = Hand(-1, a), hR = Hand(1, a + Mathf.PI), fL = Foot(-1, a + 1.9f), fR = Foot(1, a + Mathf.PI + 1.9f), fingers = V(0, -.4f, 1), elbow = .7f, tailLift = 26, tailCurl = 12, footPitch = 46 };
        }

        Pose Down() => new() { hips = V(0, .13f, 0), hipsR = Quaternion.Euler(-82, 0, 12), chestR = Quaternion.Euler(-86, 0, 6), headR = Quaternion.Euler(-80, 24, 0), hL = V(-.36f, .05f, -.42f), hR = V(.34f, .05f, -.28f), fL = V(-.15f, .06f, .28f), fR = V(.17f, .06f, .24f), fingers = V(0, 0, -1), elbow = .5f, tailLift = 40, tailCurl = 8, footPitch = -50 };

        // ------------------------------------------------------------ emotes
        static Pose Stand(float bob = 0) => new() { hips = V(0, .41f + bob, -.02f), hipsR = Pitch(4), chestR = Pitch(0), headR = Pitch(0), hL = V(-.21f, .40f + bob, .05f), hR = V(.21f, .40f + bob, .05f), fL = V(-.11f, .055f, .02f), fR = V(.11f, .055f, .02f), fingers = V(0, -1, .1f), elbow = .8f, tailLift = -10, tailCurl = 16 };

        Pose Acting(in Pose was)
        {
            float t = avatar.EmoteTime; Pose p; switch (acting)
            {
                case Emote.Laugh:      // rocks back, holds its belly, slaps the ground
                    { p = Sit(seed); float s = Mathf.Sin(t * 26), rock = Mathf.Sin(t * 3.4f), slap = Mathf.Max(0, Mathf.Sin(t * 7 - 2)); p.hips.y += Mathf.Abs(s) * .030f; p.hipsR = Pitch(-10 + rock * 13); p.chestR = Pitch(-14 + rock * 20 + s * 6); p.headR = Pitch(-34 + rock * 14 + s * 8); p.hL = V(-.06f, .36f + s * .008f, .10f); p.hR = Vector3.Lerp(V(.06f, .34f, .12f), V(.30f, .06f + slap * .34f, .10f), t > .8f ? 1 : 0); p.fL.y += Mathf.Max(0, s) * .05f; p.fR.y += Mathf.Max(0, -s) * .05f; p.tailCurl = 30; return p; }
                case Emote.Dance:
                    { float b = t * 7.2f, s = Mathf.Sin(b), h = Mathf.Abs(Mathf.Cos(b)); p = Stand(-.03f + h * .045f); p.hips.x = s * .055f; p.hipsR = Quaternion.Euler(6, s * 22, -s * 12); p.chestR = Quaternion.Euler(-4, -s * 18, s * 10); p.headR = Quaternion.Euler(-6 + h * 10, s * 14, -s * 12); bool alt = Mathf.Repeat(t, 3.5f) > 1.75f; p.hL = alt ? V(-.24f, .92f + s * .10f, .05f) : V(-.20f, .55f + s * .20f, .16f); p.hR = alt ? V(.24f, .92f - s * .10f, .05f) : V(.20f, .55f - s * .20f, .16f); p.fL.y += Mathf.Max(0, s) * .11f; p.fR.y += Mathf.Max(0, -s) * .11f; p.fingers = alt ? V(0, 1, .2f) : V(0, .2f, 1); p.tailLift = 24; p.tailCurl = 20 + s * 14; return p; }
                case Emote.Wave: { p = Stand(); float s = Mathf.Sin(t * 13); p.hR = V(.26f + s * .10f, 1.02f - Mathf.Abs(s) * .03f, .10f); p.chestR = Quaternion.Euler(-4, 0, -7); p.headR = Quaternion.Euler(-6, 0, 8); p.fingers = V(0, 1, .15f); p.tailLift = 14; return p; }
                case Emote.Chest: { p = Stand(.02f); float b = t / .115f; float l = Mathf.Abs(Mathf.Sin(b * Mathf.PI * .5f)), r = Mathf.Abs(Mathf.Cos(b * Mathf.PI * .5f)); p.chestR = Pitch(-13); p.headR = Pitch(-20); p.hL = V(-.055f - l * .10f, .74f, .13f + l * .12f); p.hR = V(.055f + r * .10f, .74f, .13f + r * .12f); p.elbow = 1.4f; p.fingers = V(0, .5f, 1); return p; }
                case Emote.Flip:
                    { float u = Mathf.Clamp01(t / Emotes.Length(Emote.Flip)), a = Mathf.SmoothStep(0, 1, Mathf.Clamp01((u - .1f) / .8f)) * 360, hop = Mathf.Sin(u * Mathf.PI), tuck = Mathf.Clamp01(hop * 1.6f); p = Stand(-.12f * (1 - tuck) * (1 - hop)); var q = Pitch(a); var o = V(0, .42f + hop * .62f, 0); Vector3 T(Vector3 stand, float x, float y, float z) => Vector3.Lerp(stand, o + q * V(x, y, z), tuck);
                      p.hips = T(p.hips, 0, -.06f, -.06f); p.hipsR = q * Pitch(30 * tuck); p.chestR = q * Pitch(52 * tuck); p.headR = q * Pitch(40 * tuck); p.hL = T(p.hL, -.12f, -.10f, .20f); p.hR = T(p.hR, .12f, -.10f, .20f); p.fL = T(p.fL, -.10f, -.22f, .12f); p.fR = T(p.fR, .10f, -.22f, .12f); p.fingers = q * V(0, -.3f, 1); p.tailLift = -20; return p; }
                case Emote.Eat: { p = Sit(seed); float s = Mathf.Sin(t * 11) * .012f; p.hL = V(-.04f, .52f + s, .21f); p.hR = V(.05f, .50f + s, .22f); p.headR = Pitch(8 + s * 300); return p; }
                case Emote.Poop:       // squats, strains with a hand underneath, then admires the result
                    {
                        float d = Mathf.SmoothStep(0, 1, Mathf.Clamp01(t / .25f)), show = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.95f, 1.30f, t)), strain = d * (1 - show), s = Mathf.Sin(t * 58) * strain; p = Stand(-.17f * d + .09f * show); p.hips.z = -.10f * d + .04f * show; p.hips.x = s * .004f; p.hipsR = Pitch(20 * strain + 4); p.chestR = Pitch(26 * strain - 4 * show + s * 1.6f); p.headR = Quaternion.Euler(-16 * strain + 16 * show + s * 2.5f, 14 * show, 0);
                        p.fL = V(-.17f, .055f, .04f); p.fR = V(.17f, .055f, .04f); p.hL = Vector3.Lerp(V(-.17f, .30f, .20f), V(-.12f, .30f, .16f), show); p.hR = Vector3.Lerp(V(.03f, .13f, -.21f), V(.13f, .50f, .25f), show); p.fingers = Vector3.Slerp(V(0, -.2f, -1), V(0, .3f, 1), show); p.tailLift = 34 * strain + 8; p.tailCurl = 10; return p;
                    }
                case Emote.Alert: p = Stand(.03f); p.chestR = Pitch(-5); p.headR = Pitch(-8); p.hL = V(-.10f, .56f, .15f); p.hR = V(.10f, .56f, .15f); p.fingers = V(0, -.6f, 1); p.tailLift = -34; p.tailCurl = 4; return p;
            }
            return was;
        }
        Pose Shaking(Pose p) { float s = Mathf.Sin(avatar.EmoteTime * 26); p.chestR *= Pitch(s * 4); p.headR *= Pitch(-14 + s * 5); return p; }
        /// <summary>Winds up behind the shoulder and whips forward, whatever the rest of the body is doing.</summary>
        Pose Throwing(Pose p)
        {
            float u = Mathf.Clamp01(avatar.EmoteTime / Emotes.Length(Emote.Throw)), k = act; var s = mode is MoveMode.Ground or MoveMode.Branch && speed < 1.2f ? Mix(p, Stand(), k) : p; float wind = Mathf.SmoothStep(0, 1, Mathf.Clamp01(u / .3f)), whip = Mathf.SmoothStep(0, 1, Mathf.Clamp01((u - .3f) / .25f)); var hand = Vector3.Lerp(Vector3.Lerp(s.hR, V(.24f, .98f, -.24f), wind), V(.10f, .72f, .44f), whip); s.hR = Vector3.Lerp(p.hR, hand, k); s.chestR *= Quaternion.Euler(whip * 16 * k, (wind * 26 - whip * 44) * k, 0); return s;
        }

        static Pose Mix(in Pose a, in Pose b, float k) => new()
        {
            hips = Vector3.Lerp(a.hips, b.hips, k), hL = Vector3.Lerp(a.hL, b.hL, k), hR = Vector3.Lerp(a.hR, b.hR, k), fL = Vector3.Lerp(a.fL, b.fL, k), fR = Vector3.Lerp(a.fR, b.fR, k), fingers = Vector3.Slerp(a.fingers, b.fingers, k), hipsR = Quaternion.Slerp(a.hipsR, b.hipsR, k), chestR = Quaternion.Slerp(a.chestR, b.chestR, k), headR = Quaternion.Slerp(a.headR, b.headR, k),
            elbow = Mathf.Lerp(a.elbow, b.elbow, k), tailLift = Mathf.Lerp(a.tailLift, b.tailLift, k), tailCurl = Mathf.Lerp(a.tailCurl, b.tailCurl, k), grip = Mathf.Lerp(a.grip, b.grip, k), footPitch = Mathf.Lerp(a.footPitch, b.footPitch, k)
        };

        void Write(in Pose p, MoveMode m, float t, float dt)
        {
            // lean the whole body onto slopes
            var n = Vector3.up; if (m is MoveMode.Ground or MoveMode.Downed && Physics.Raycast(transform.position + Vector3.up * .5f, Vector3.down, out var hit, 1.2f, Layers.World)) n = Vector3.Slerp(Vector3.up, hit.normal, .85f);
            groundN = Vector3.Slerp(groundN, n, 1 - Mathf.Exp(-9 * dt)); visual.rotation = m is MoveMode.Ground or MoveMode.Downed ? Quaternion.FromToRotation(Vector3.up, groundN) * transform.rotation : transform.rotation;
            var R = visual.rotation; Vector3 W(Vector3 l) => visual.TransformPoint(l); Vector3 D(float x, float y, float z) => R * V(x, y, z);
            rig.Move(hips, p.hips); rig.Rotate(hips, p.hipsR); rig.Rotate(spine, Quaternion.Slerp(p.hipsR, p.chestR, .5f)); rig.Rotate(chest, p.chestR);
            bool calm = m is MoveMode.Ground or MoveMode.Branch; var look = m == MoveMode.Downed || act > .5f ? Quaternion.identity : Quaternion.Euler((Mathf.PerlinNoise(t * .35f, 3) - .5f) * 26, (Mathf.PerlinNoise(t * .28f, 8) - .5f) * (calm ? 120 : 60) * (speed > 2 ? .3f : 1), 0);
            var headQ = p.headR * look; rig.Rotate(neck, Quaternion.Slerp(p.chestR, headQ, .5f)); rig.Rotate(head, headQ);
            rig.Rotate(aL, p.chestR); rig.Rotate(aR, p.chestR); rig.Rotate(eL, p.chestR); rig.Rotate(eR, p.chestR); rig.Rotate(tL, p.hipsR); rig.Rotate(tR, p.hipsR); rig.Rotate(sL, p.hipsR); rig.Rotate(sR, p.hipsR);
            rig.Reach(aL, eL, hL, W(p.hL), D(-p.elbow, -.35f, -.8f), .05f); rig.Reach(aR, eR, hR, W(p.hR), D(p.elbow, -.35f, -.8f), .05f); rig.Reach(tL, sL, fL, W(p.fL), D(-.45f, .25f, 1)); rig.Reach(tR, sR, fR, W(p.fR), D(.45f, .25f, 1));
            var f = R * p.fingers; var palm = p.fingers.y > .6f ? D(0, 0, 1) : D(0, -1, 0); rig.Aim(hL, FingL, PalmL, f, palm); rig.Aim(hR, V(-FingL.x, FingL.y, FingL.z), V(-PalmL.x, PalmL.y, PalmL.z), f, palm); rig.Rotate(fL, Pitch(p.footPitch)); rig.Rotate(fR, Pitch(p.footPitch));
            // tail: curl plus lazy follow-through
            var q = p.hipsR * Pitch(p.tailLift - Mathf.DeltaAngle(0, p.hipsR.eulerAngles.x) * .55f); float drag = Mathf.Clamp(-yawLag * .035f, -16, 16), fall = Mathf.Clamp(vel.y * 1.6f, -14, 14);
            for (int i = 0; i < 6; i++) { q *= Quaternion.Euler(p.tailCurl * .25f - fall * .5f + Mathf.Sin(t * 1.7f - i * .8f) * 4, drag + Mathf.Sin(t * 1.25f - i * .7f) * 7, 0); rig.Rotate(tail[i], q); }
            blink -= dt; if (blink < 0) blink = 1.6f + Mathf.PerlinNoise(t, 1) * 4; eyes.t.localScale = m == MoveMode.Downed ? new Vector3(1, .12f, 1) : blink < .12f ? new Vector3(1, .15f, 1) : Vector3.one;
        }
    }
}
