using UnityEngine;

namespace WildGuess
{
    /// <summary>Hunter body, weapon and flashlight handling. In first person the same arms hold the same things in front of the camera. Walking and running: HunterGait.cs.</summary>
    [DefaultExecutionOrder(60)]
    public class HunterAnimator : MonoBehaviour
    {
        public Transform visual, holder; public HunterAvatar avatar; PoseRig rig; PoseRig.Bone hips, spine, chest, neck, head, lids; readonly PoseRig.Bone[] L = new PoseRig.Bone[6], R = new PoseRig.Bone[6], FL = new PoseRig.Bone[15], FR = new PoseRig.Bone[15]; readonly HunterGait gait = new();
        WeaponRig[] guns; WeaponRig gun; WeaponDef def; HunterArsenal ars; GameConfig cfg; HunterPlayer player; readonly ZipRide zip = new(); GameObject clamp; HandPose pinch, pinchR, grab; readonly GameObject[] gadgets = new GameObject[3]; readonly Material[] screens = new Material[3]; Gadget inHand; Transform torch; Light lamp, spill; Renderer shaft, lens; Quaternion[] nowL, nowR; Quaternion chestQ, headQ, hipsQ;
        bool fp, scoped, free, longGun, blade, working; float dt, slip, zipping, swim, stroke, tool, vault, tuck, armed, raise, holdL, busy, lensOn = -1, sx, sy, lastYaw, lastPitch, pitch, aimT, fall, wet, raised, groundL, groundR; Vector3 nudge, grip, nudgeR, gripR, slopeL = Vector3.up, slopeR = Vector3.up;
        const float UpperArm = .292f, Forearm = .264f, Leg = .797f; static readonly Vector3 Fing = new Vector3(-.244f, -.947f, .208f).normalized, Palm = new Vector3(.968f, -.249f, 0).normalized;      // how the left hand hangs in the model: ArtSource/hunter.py
        /// <summary>Where the end of the barrel is seen, if there is a gun in hand.</summary>
        public Vector3? Muzzle { get { var d = avatar.Arsenal.Def; if (d == null || d.melee || armed < .5f || scoped) return null; var p = holder.TransformPoint(d.muzzle); return avatar.FirstPerson ? InHand.Seen(p) : p; } }
        /// <summary>The same steps for the feet, the head and the sound of the boots.</summary>
        public HunterGait Gait => gait;

        void Start()
        {
            rig = new PoseRig(visual); hips = rig["hips"]; spine = rig["spine"]; chest = rig["chest"]; neck = rig["neck"]; head = rig["head"]; lids = rig["lids"]; string[] n = { "arm", "fore", "hand", "thigh", "shin", "foot" }; for (int i = 0; i < 6; i++) { L[i] = rig[n[i] + ".L"]; R[i] = rig[n[i] + ".R"]; }
            cfg = GameConfig.Get; string[] f = { "thumb", "index", "middle", "ring", "pinky" }; for (int i = 0; i < 15; i++) { FL[i] = rig[$"{f[i / 3]}{i % 3 + 1}.L"]; FR[i] = rig[$"{f[i / 3]}{i % 3 + 1}.R"]; } nowL = (Quaternion[])cfg.relaxedLeft.fingers.Clone(); nowR = (Quaternion[])cfg.relaxedRight.fingers.Clone(); MakeTorch();
            var w = cfg.weapons; guns = new WeaponRig[w.Length]; for (int i = 0; i < w.Length; i++) guns[i] = new WeaponRig(w[i], holder) { Mine = avatar.FirstPerson }; if (avatar.FirstPerson) { InHand.Mark(holder.gameObject, true); InHand.Mark(torch.gameObject, true); }
            Quaternion Turned(Vector3 fing, Vector3 palm) => Quaternion.LookRotation(fing, palm) * Quaternion.Inverse(Quaternion.LookRotation(Fing, Palm)); pinch = new HandPose { fingers = new Quaternion[15], rot = Turned(new Vector3(.50f, .10f, .85f), new Vector3(.62f, -.76f, -.20f)) }; for (int i = 0; i < 15; i++) pinch.fingers[i] = Quaternion.Slerp(cfg.relaxedLeft.fingers[i], cfg.torchHand.fingers[i], i < 3 ? .30f : i < 6 ? .42f : .72f);       // thumb and forefinger hold the round, the rest curl away
            pinchR = new HandPose { rot = Mirror(pinch.rot), fingers = System.Array.ConvertAll(pinch.fingers, Mirror) }; grab = new HandPose { fingers = new Quaternion[15], rot = Turned(new Vector3(.55f, .35f, .75f), new Vector3(.62f, .70f, -.35f)) }; for (int i = 0; i < 15; i++) grab.fingers[i] = Quaternion.Slerp(cfg.relaxedLeft.fingers[i], cfg.torchHand.fingers[i], .60f);
            foreach (var g in new[] { Gadget.Monkey, Gadget.Rifle }) { var o = gadgets[(int)g] = Instantiate(g == Gadget.Monkey ? cfg.monkeyTracker : cfg.rifleTracker, transform); foreach (var c in o.GetComponentsInChildren<Collider>()) Destroy(c); foreach (var r in o.GetComponentsInChildren<Renderer>()) if (r.name == "Screen") screens[(int)g] = r.material; if (avatar.FirstPerson) InHand.Mark(o, true); o.SetActive(false); } player = GetComponent<HunterPlayer>();
        }
        void OnDestroy() { zip.Show(false, default, transform); foreach (var m in screens) if (m) Destroy(m); }

        void MakeTorch()
        {
            torch = Instantiate(cfg.flashlight, transform).transform; torch.name = "Flashlight"; Renderer Part(string n) => System.Array.Find(torch.GetComponentsInChildren<Renderer>(true), r => r.name == n); lens = Part("Glow"); clamp = Part("Clamp").gameObject; torch.gameObject.SetActive(false);
            var g = new GameObject("Light").transform; g.SetParent(torch, false); g.localPosition = Vector3.forward * .13f; lamp = g.gameObject.AddComponent<Light>(); lamp.type = LightType.Spot; lamp.range = 32; lamp.spotAngle = 44; lamp.innerSpotAngle = 9; lamp.color = new Color(1, .93f, .78f); lamp.shadows = LightShadows.Soft; lamp.shadowStrength = 1; lamp.shadowNearPlane = .45f; lamp.shadowBias = .04f; lamp.shadowNormalBias = .3f; shaft = LightBeam.Make(g, 10, 3.6f, cfg.beam);
            spill = new GameObject("Spill").AddComponent<Light>(); spill.transform.SetParent(torch, false); spill.type = LightType.Point; spill.range = 1.3f; spill.color = lamp.color; spill.shadows = LightShadows.None;       // what the ground throws back onto your own hands
        }

        static Quaternion Mirror(Quaternion q) => new(q.x, -q.y, -q.z, q.w); static Vector3 Mirror(Vector3 v) => new(-v.x, v.y, v.z); static Quaternion P(float a) => Quaternion.AngleAxis(a, Vector3.right); static Quaternion Y(float a) => Quaternion.AngleAxis(a, Vector3.up); static Vector3 V(float x, float y, float z) => new(x, y, z);
        static float Ease(float t) => Mathf.SmoothStep(0, 1, t); void To(ref float x, float to, float speed) => x = Mathf.MoveTowards(x, to, dt * speed);

        void LateUpdate()
        {
            dt = Time.deltaTime; if (dt <= 0) return; fp = avatar.FirstPerson; ars = avatar.Arsenal; def = ars.Def; longGun = def is { twoHanded: true }; blade = def is { melee: true }; if (fp) { if (!player) player = GetComponent<HunterPlayer>(); InHand.Set(Camera.main); }
            bool through = fp && player && player.Scoped; if (through != scoped) { scoped = through; foreach (var r in GetComponentsInChildren<Renderer>(true)) r.forceRenderingOff = scoped; } free = !avatar.Swimming && !avatar.Vaulting; To(ref swim, avatar.Swimming ? 1 : 0, 3.5f); To(ref vault, avatar.Vaulting && avatar.Vault < .78f ? 1 : 0, 9);
            gun = def != null ? guns[ars.Current.kind] : null; for (int i = 0; i < guns.Length; i++) { bool on = guns[i] == gun && armed > .03f && !scoped; if (guns[i].Model.activeSelf != on) guns[i].Model.SetActive(on); } gun?.Step(ars, dt); working = gun is { Busy: true };
            if (avatar.Shown != Gadget.None) inHand = avatar.Shown; To(ref tool, avatar.Shown != Gadget.None && free && !working ? 1 : 0, 4.5f); raised = Ease(tool); wet = Ease(swim); To(ref slip, avatar.SlipLeft > .35f ? 1 : 0, avatar.SlipLeft > .35f ? 5 : 2.6f); fall = Ease(slip); To(ref zipping, avatar.Zipping ? 1 : 0, 6); zip.Show(avatar.Zipping, avatar.ZipGrip, transform); To(ref armed, def != null && free ? 1 : 0, 5);
            aimT = fp ? player ? player.AimT : 0 : Mathf.MoveTowards(aimT, avatar.Aiming ? 1 : 0, dt * 5.5f); bool ready = avatar.Aiming || Time.time - ars.LastShot < 1.6f || ars.Reloading || Time.time - ars.LastSwing < .9f; To(ref raise, ready ? 1 : 0, ready ? 7.5f : 2.4f);
            Body(); Legs(); Hold(); Torch(); var gadget = Tracker(); Arms(gadget);
        }

        // ------------------------------------------------------------ hips to head
        void Body()
        {
            if (!fp) { visual.localRotation = Quaternion.Euler(-78 * fall + 70 * wet, 0, 0); visual.localPosition = V(0, .16f * fall + .96f * wet, -.55f * fall - 1.08f * wet); } pitch = avatar.Pitch; if (fp) { visual.localPosition = V(0, 0, -.34f * Mathf.InverseLerp(8, 70, pitch)); pitch = Mathf.Min(pitch, 12); }       // step the body back so you see your boots, not your own chest
            bool ground = avatar.Grounded && free && !avatar.Zipping; gait.Tick(ground ? transform.InverseTransformDirection(avatar.Velocity) : Vector3.zero, transform.eulerAngles.y, ground, dt); float up = Ease(raise) * armed, breath = Mathf.Sin(Time.time * 1.7f); Vector3 p = gait.PelvisTurn, c = gait.ChestTurn;
            // a long gun is shouldered with the right side back; a pistol is held out with the right side forward
            float twist = longGun ? Mathf.Lerp(16, 34, up) * armed : def != null ? -16 * up : 0; hipsQ = Quaternion.Euler(0, gait.Facing + p.y + twist * .25f, 0) * Quaternion.Euler(p.x, 0, p.z); rig.Rotate(hips, hipsQ);
            chestQ = Y(twist + c.y * Mathf.Lerp(1, .45f, up)) * P(Mathf.Clamp(pitch, -50, 45) * Mathf.Lerp(.22f, .42f, up) + c.x + breath * 1.1f) * Quaternion.AngleAxis(c.z, Vector3.forward); headQ = P(Mathf.Clamp(pitch, -60, 55) * .85f - 58 * wet) * Quaternion.Euler(0, 0, longGun ? -10 * aimT : 0);
        }

        void Legs()
        {
            HunterGait.Foot l = gait.Left, r = gait.Right; bool air = !avatar.Grounded && swim <= 0; if (swim > 0) { float k = Time.time * 7; l.at = Vector3.Lerp(l.at, V(-.11f, .16f, .05f + Mathf.Sin(k) * .17f), wet); r.at = Vector3.Lerp(r.at, V(.11f, .16f, .05f - Mathf.Sin(k) * .17f), wet); l.pitch = r.pitch = Mathf.Lerp(l.pitch, 48, wet); }
            else if (air || zipping > 0) { float rise = Mathf.Clamp(avatar.Velocity.y * .05f, -.12f, .14f); l.at += V(0, .15f + rise, .10f); r.at += V(0, .22f + rise * .5f, -.10f); l.pitch += 22; r.pitch += 34; }
            // each foot finds the ground under it: slopes, steps, roots
            bool level = !air && swim <= 0 && zipping <= 0 && fall < .05f && !avatar.Vaulting; float Under(ref HunterGait.Foot f, ref float h, ref Vector3 n) { float to = 0; var up = Vector3.up; if (level) { var o = visual.TransformPoint(V(f.at.x, 0, f.at.z + .04f)); if (Physics.Raycast(o + Vector3.up * .45f, Vector3.down, out var hit, .95f, Layers.World, QueryTriggerInteraction.Ignore) && hit.normal.y > .55f) { to = Mathf.Clamp(hit.point.y - o.y, -.34f, .40f); up = hit.normal; } } float k = 1 - Mathf.Exp(-20 * dt); h = Mathf.Lerp(h, to, k); n = Vector3.Slerp(n, up, k); f.at.y += h; return h; }
            float hl = Under(ref l, ref groundL, ref slopeL), hr = Under(ref r, ref groundR, ref slopeR); var at = hips.restPos + gait.Pelvis + V(0, Mathf.Min(0, Mathf.Min(hl, hr)) * .9f, 0); if (longGun || !fp) at.y -= .012f * raise;
            // the pelvis comes down as far as the standing leg needs: that is what makes people bob
            float Need(PoseRig.Bone thigh, in HunterGait.Foot f) { var j = at + hipsQ * (thigh.restPos - hips.restPos); float dx = j.x - f.at.x, dz = j.z - f.at.z; return (j.y - f.at.y - Mathf.Sqrt(Mathf.Max(.09f, Leg * Leg - dx * dx - dz * dz))) * f.load - (1 - f.load) * .1f; } if (!air && swim <= 0) { float d = Mathf.Max(Need(L[3], l), Need(R[3], r)); at.y -= .5f * (d + Mathf.Sqrt(d * d + .00012f)); }
            rig.Move(hips, at); rig.Rotate(spine, Quaternion.Slerp(hipsQ, chestQ, .5f)); rig.Rotate(chest, chestQ); rig.Rotate(neck, Quaternion.Slerp(chestQ, headQ, .6f)); rig.Rotate(head, headQ); for (int i = 0; i < 6; i++) { var q = i < 3 ? chestQ : hipsQ; rig.Rotate(L[i], q); rig.Rotate(R[i], q); }
            void One(PoseRig.Bone[] limb, in HunterGait.Foot f, float s, Vector3 n) { var turn = Y(gait.Facing + s * 7); rig.Reach(limb[3], limb[4], limb[5], visual.TransformPoint(f.at), visual.rotation * (turn * V(s * .06f, 0, 1))); var tilt = Quaternion.Slerp(Quaternion.identity, Quaternion.FromToRotation(Vector3.up, Quaternion.Inverse(visual.rotation) * n), f.load); rig.Rotate(limb[5], tilt * turn * P(f.pitch)); } One(L, l, -1, slopeL); One(R, r, 1, slopeR);
        }

        // ------------------------------------------------------------ the weapon
        /// <summary>How much room there is in front for something that long: 0 plenty, 1 pressed against it. The gun is drawn back and its barrel lifted before it touches.</summary>
        float Cramped(Vector3 from, Vector3 dir, float length, out float gap)
        {
            gap = Physics.SphereCast(from - dir * .05f, .07f, dir, out var h, length + .25f, Layers.World, QueryTriggerInteraction.Ignore) ? h.distance : 9; float to = Mathf.InverseLerp(length + .10f, length * .42f, gap); tuck = Mathf.Lerp(tuck, to, 1 - Mathf.Exp(-(to > tuck ? 16 : 8) * dt)); return tuck;
        }

        // a slash from the right, one back from the left, and a stab: time, place in front of the eye, turn. The edge of the blade is its lower side
        static readonly (float t, Vector3 at, Vector3 turn)[] Slash = { (0, V(.165f, -.165f, .42f), V(-24, -20, 14)), (.16f, V(.27f, -.03f, .38f), V(-46, 34, -40)), (.34f, V(.06f, -.12f, .56f), V(-26, -10, -72)), (.50f, V(-.17f, -.20f, .48f), V(-2, -58, -88)), (.66f, V(-.12f, -.25f, .42f), V(-8, -50, -52)), (1, V(.165f, -.165f, .42f), V(-24, -20, 14)) },
            Back = { (0, V(.165f, -.165f, .42f), V(-24, -20, 14)), (.18f, V(-.13f, -.10f, .46f), V(-34, -62, 44)), (.36f, V(.05f, -.12f, .58f), V(-34, -4, 74)), (.52f, V(.27f, -.16f, .48f), V(-16, 42, 84)), (.68f, V(.27f, -.20f, .43f), V(-16, 34, 56)), (1, V(.165f, -.165f, .42f), V(-24, -20, 14)) },
            Stab = { (0, V(.165f, -.165f, .42f), V(-24, -20, 14)), (.24f, V(.19f, -.150f, .31f), V(-20, -12, 22)), (.40f, V(.140f, -.150f, .62f), V(-24, -25, 20)), (.54f, V(.140f, -.158f, .60f), V(-22, -25, 22)), (1, V(.165f, -.165f, .42f), V(-24, -20, 14)) };
        static (Vector3, Vector3) At((float t, Vector3 at, Vector3 turn)[] k, float t) { for (int i = 1; i < k.Length; i++) if (t < k[i].t) { float u = Mathf.InverseLerp(k[i - 1].t, k[i].t, t); u = i == 2 || i == 3 && k.Length > 5 ? u : Ease(u); return (Vector3.Lerp(k[i - 1].at, k[i].at, u), Vector3.Lerp(k[i - 1].turn, k[i].turn, u)); } return (k[^1].at, k[^1].turn); }
        float reach; (Vector3 at, Vector3 turn) Swing() { float t = (Time.time - ars.LastSwing) / ars.SwingLength; reach = ars.Stabbing ? Mathf.Clamp01(Mathf.Sin(Mathf.Clamp01(t) * Mathf.PI) * 1.3f) : 0; return At(ars.Stabbing ? Stab : ars.SwingCount % 2 == 0 ? Slash : Back, Mathf.Clamp01(t)); }

        void Hold()
        {
            float since = Time.time - ars.LastShot, kick = since > .03f ? Mathf.Exp(-(since - .03f) * 10) : since / .03f, rl = ars.Reloading ? 1 : 0, run = gait.Run * gait.Amount, amp = gait.Amount, a = gait.Phase * Mathf.PI * 2, step = Mathf.Cos(a * 2 - .3f), side = Mathf.Cos(a); Vector3 shift = gun?.Shift ?? default, tilt = gun?.Tilt ?? default; if (def == null) kick = 0;
            if (fp)
            {
                var cam = Camera.main.transform; float yaw = cam.eulerAngles.y, pt = cam.eulerAngles.x; sx = Mathf.Lerp(sx, Mathf.Clamp(Mathf.DeltaAngle(lastYaw, yaw) / dt * .012f, -5, 5), 1 - Mathf.Exp(-9 * dt)); sy = Mathf.Lerp(sy, Mathf.Clamp(Mathf.DeltaAngle(lastPitch, pt) / dt * .012f, -5, 5), 1 - Mathf.Exp(-9 * dt)); lastYaw = yaw; lastPitch = pt; float t = Ease(aimT), hip = (1 - t) * (1 - rl);
                var at = def != null ? Vector3.Lerp(def.hold, def.ads, t) : V(.14f, -.3f, .3f); var turn = def != null ? def.holdTilt * hip : default; if (blade) (at, turn) = Swing(); float busyKnife = blade ? Mathf.Clamp01((Time.time - ars.LastSwing) / ars.SwingLength) < 1 ? 0 : 1 : 1; hip *= busyKnife;
                // carried by a walking body: from side to side once in two steps, down with every step, with a little roll
                at += (V(side * .0095f, step * .0065f, 0) * (amp * (1 + run * 1.1f)) + V(-sx * .003f, sy * .002f + Mathf.Sin(Time.time * 1.6f) * .002f, 0)) * Mathf.Lerp(1, .26f, t) + V(0, 0, -kick * (longGun ? .050f : .034f)) * Mathf.Lerp(1, .8f, t); at.y -= (1 - armed) * .3f + run * .035f * hip + fall * .10f; if (raised > 0) at += (longGun ? V(.07f, -.075f, -.05f) : V(.03f, -.015f, 0)) * raised; at += shift;
                float longest = blade ? .42f : def != null ? Mathf.Lerp(def.hold.z, def.ads.z, t) + def.muzzle.z : .45f, near = Cramped(cam.position, cam.forward, longest, out float gap); InHand.Front = Mathf.MoveTowards(InHand.Front, gap < longest + .45f ? 1 : 0, dt * 7); near *= Mathf.Lerp(1, .30f, t) * (1 - rl * .7f) * (blade ? 0 : 1); at += (longGun ? V(.02f, -.05f, -.17f) : V(-.02f, -.01f, -.13f)) * near;
                holder.SetPositionAndRotation(cam.TransformPoint(at), cam.rotation * Quaternion.Euler((longGun ? -46 : -34) * near, (longGun ? -16 : -8) * near, 0) * Quaternion.Euler(-kick * (longGun ? 4 : 7.5f) + run * (longGun ? 11 : 15) * hip - sy * .5f + step * amp * .7f * (1 - t), -run * (longGun ? 26 : 10) * hip + sx * .6f, -side * amp * 1.1f * (1 - t) - kick * 1.5f) * Quaternion.Euler(tilt) * Quaternion.Euler(longGun ? 9 * raised : 0, longGun ? -16 * raised : 0, 0) * Quaternion.Euler(turn)); return;
            }
            if (def == null) return; float up = Ease(raise), nearW = blade ? 0 : Cramped(avatar.Eye - transform.forward * .1f + Vector3.down * .22f, transform.forward, .32f + def.muzzle.z, out _); var body = visual.rotation; var aim = body * P(pitch); Vector3 eye = visual.TransformPoint(V(0, 1.50f, 0) + gait.Pelvis * .8f);
            if (longGun)
            {
                // low ready: the stock at the shoulder, the barrel down across the body; at the run it is pumped a little from side to side
                var restQ = body * chestQ * Quaternion.Euler(30 + step * 1.5f * amp - pitch * .3f - run * 26, -34 - side * (2 + run * 7) * amp - run * 16, -8 - run * 10); var restP = visual.TransformPoint(V(.135f + side * .012f * amp, 1.135f + run * .06f, .255f) + gait.Pelvis + V(0, step * .010f * amp, 0));
                var aimQ = aim * P(-kick * 6 - 58 * nearW) * Quaternion.Euler(tilt * .8f); var aimP = eye + aim * V(.105f, Mathf.Lerp(-.035f, -.022f, aimT), .285f - kick * .045f - .10f * nearW) + aim * (shift * .5f); holder.SetPositionAndRotation(Vector3.Lerp(restP, aimP, up), Quaternion.Slerp(restQ, aimQ, up)); return;
            }
            // one hand: at rest the arm hangs half bent and swings with the steps, the barrel towards the ground; raised, it points where the eyes look
            Arm(1, Mathf.Lerp(2, -10, run) + gait.Swing * Mathf.Lerp(9, 34, run), Mathf.Lerp(48, 86, run) + gait.Swing * Mathf.Lerp(7, 10, run), 9, out var wrist, out var fore, out _); var hang = Quaternion.LookRotation(Vector3.Slerp(fore, body * V(-.10f, -.55f, .83f), .55f), body * Vector3.up); if (blade) hang *= Quaternion.Euler(-8, 0, 10);
            var hangP = wrist - hang * def.right.pos; Vector3 outP; Quaternion outQ; if (blade) { var (at, turn) = Swing(); outQ = aim * Quaternion.Euler(turn); outP = eye + aim * (at + V(.02f, -.02f, .02f)); } else { outQ = aim * P(-kick * 11 - 58 * nearW) * Quaternion.Euler(tilt * .8f); outP = eye + aim * (V(Mathf.Lerp(.115f, .070f, aimT), Mathf.Lerp(-.03f, .045f, aimT), .515f - kick * .05f - .16f * nearW) + shift * .6f); }
            holder.SetPositionAndRotation(Vector3.Lerp(hangP, outP, up), Quaternion.Slerp(hang, outQ, up));
        }

        // ------------------------------------------------------------ flashlight and tracker
        /// <summary>In the left hand beside a pistol or a knife, clipped under a gun that needs both, or tucked away while the hands are busy.</summary>
        void Torch()
        {
            float run = gait.Run * gait.Amount, amp = gait.Amount, a = gait.Phase * Mathf.PI * 2; clipped = longGun && armed > .1f; bool lit = avatar.TorchOn; tucked = working || tool > .3f || !free; if (!torch.gameObject.activeSelf) torch.gameObject.SetActive(true); var cam = fp ? Camera.main.transform : null; clamp.SetActive(clipped); torch.localScale = Vector3.one * (clipped ? def.torchSize : 1);
            if (clipped) torch.SetPositionAndRotation(holder.TransformPoint(def.torchMount), holder.rotation); else if (tucked) { var body = fp ? cam : visual; torch.SetPositionAndRotation(body.TransformPoint(fp ? V(-.26f, -.10f, .16f) : V(-.105f, 1.29f, .125f)), fp ? body.rotation : transform.rotation * P(pitch)); }       // tucked under the chin strap
            else if (fp) { float t = Ease(aimT); var at = cam.TransformPoint(Vector3.Lerp(V(-.200f, -.185f, .42f), V(-.150f, -.150f, .44f), t) + (V(Mathf.Cos(a + .5f) * .009f, Mathf.Cos(a * 2 - .5f) * .007f, 0) * (amp * (1 + run)) + V(-sx * .003f, sy * .002f, 0)) * (1 - t * .7f) + V(0, -run * .05f - fall * .1f, 0)); torch.SetPositionAndRotation(at, Quaternion.LookRotation(cam.position + cam.forward * 14 - at, cam.up) * Quaternion.Euler(run * 7 - sy * .6f, sx * .8f, 0)); }
            else { float up = Ease(raise) * armed; Arm(-1, -8 - gait.Swing * 30, 88 - gait.Swing * 10, 12, out var w, out _, out _); var at = visual.TransformPoint(Vector3.Lerp(V(-.205f, 1.25f, .34f), V(-.135f, 1.44f, .37f), up) + gait.Pelvis + V(0, -Mathf.Sin(pitch * Mathf.Deg2Rad) * .12f, -gait.Swing * .035f)); torch.SetPositionAndRotation(Vector3.Lerp(at, w, run * .55f), visual.rotation * Y(gait.ChestTurn.y * .35f) * P(pitch + 3 + run * 9 + Mathf.Cos(a * 2) * amp * (1 + run * 2))); }
            float dip = Mathf.PerlinNoise(Time.time * .13f, transform.GetInstanceID() * .37f) > .80f && Mathf.PerlinNoise(Time.time * 19, 5) < .46f ? .12f : 1; lamp.enabled = lit; lamp.intensity = 160 * dip; spill.enabled = lit && fp; if (spill.enabled) { spill.transform.position = cam.TransformPoint(V(0, .06f, .10f)); spill.intensity = .07f * dip; } shaft.enabled = lit && !fp; if (lit && fp) lamp.transform.rotation = Quaternion.LookRotation(cam.position + cam.forward * 14 - lamp.transform.position); else lamp.transform.localRotation = Quaternion.identity;
            float glow = lit ? 3 * dip : 0; if (glow != lensOn) { lensOn = glow; lens.material.SetFloat("_Emission", glow); }
        }
        bool clipped, tucked;

        Transform Tracker()
        {
            for (int i = 1; i < 3; i++) { bool on = i == (int)inHand && tool > .02f; if (gadgets[i].activeSelf != on) gadgets[i].SetActive(on); } var gadget = tool > .02f && inHand != Gadget.None ? gadgets[(int)inHand].transform : null; if (!gadget) return null; float a = gait.Phase * Mathf.PI * 2, amp = gait.Amount;
            var body = fp ? Camera.main.transform : visual; var at = fp ? V(-.105f - sx * .003f + Mathf.Cos(a) * .006f * amp, -.105f + Mathf.Cos(a * 2) * .006f * amp + sy * .002f - (1 - raised) * .28f, .335f) : V(-.13f, 1.33f - (1 - raised) * .3f, .36f) + gait.Pelvis; gadget.SetPositionAndRotation(body.TransformPoint(at), body.rotation * Quaternion.Euler(fp ? 4 + 30 * (1 - raised) : 12, fp ? 10 : 8, 0));
            var m = screens[(int)inHand]; if (m) { m.SetFloat("_Angle", avatar.Turn); m.SetFloat("_North", -transform.eulerAngles.y); m.SetFloat("_Signal", avatar.Signal); m.SetFloat("_Age", Time.time - avatar.ReadAt); m.SetFloat("_Ping", Time.time - avatar.PingAt); m.SetFloat("_Charge", avatar.Charge(inHand)); } return gadget;
        }

        // ------------------------------------------------------------ arms and hands
        /// <summary>An arm that hangs from the shoulder: flex lifts it forwards, bend folds the elbow, out holds it away from the ribs.</summary>
        void Arm(float side, float flex, float bend, float outwards, out Vector3 wrist, out Vector3 fore, out Vector3 pole)
        {
            var arm = side > 0 ? R[0] : L[0]; var sh = arm.t.parent.TransformPoint(arm.localPos); var q = visual.rotation * Y(gait.ChestTurn.y * .8f); float o = outwards * Mathf.Deg2Rad; var up = q * (P(-flex) * V(side * Mathf.Sin(o), -Mathf.Cos(o), 0)); fore = q * (P(-flex - bend) * V(-side * Mathf.Sin(bend * .0035f), -1, 0)).normalized; var elbow = sh + up * UpperArm; wrist = elbow + fore * Forearm; pole = elbow - (sh + wrist) * .5f;
        }

        /// <summary>Puts a hand on what it holds, or lets it hang, and closes the fingers to match.</summary>
        void Hand(PoseRig.Bone[] limb, PoseRig.Bone[] fingers, Quaternion[] now, Transform item, HandPose hold, HandPose idle, float w, Vector3 swing, Vector3 nudge, Vector3 pole, Vector3 lead, float slack, Vector3 fing, Vector3 palm, Vector3 down, Vector3 inward)
        {
            bool on = item && hold != null && w > .01f; var to = on ? Vector3.Lerp(swing, item.TransformPoint(hold.pos + nudge), w) : swing; if (on && lead != default) rig.Lead(limb[0], limb[1], limb[2], to, lead); else rig.Reach(limb[0], limb[1], limb[2], to, pole, slack); var end = limb[2]; var was = end.t.rotation; rig.Aim(end, fing, palm, down, inward); var want = end.t.rotation; end.t.rotation = was; if (on) want = Quaternion.Slerp(want, item.rotation * hold.rot * end.rest, w); rig.Roll(limb[1], end, want, .62f);
            var turn = want * Quaternion.Inverse(end.rest); var set = on && w > .35f ? hold.fingers : idle.fingers; float k = 1 - Mathf.Exp(-16 * dt); for (int i = 0; i < 15; i++) { now[i] = Quaternion.Slerp(now[i], set[i], k); fingers[i].t.rotation = turn * now[i] * fingers[i].rest; }
        }
        /// <summary>In first person the forearms come from below, at the angle each grip asks for, whatever the gun is doing.</summary>
        Vector3 Lead(HandPose h, float side) { if (!fp) return default; var c = Camera.main.transform; if (side > 0 && blade) return c.rotation * Vector3.Slerp(V(.34f, -.70f, -.63f), V(.24f, -.76f, -.60f), reach); if (side > 0 && longGun) return c.rotation * Vector3.Slerp(V(.26f, -.62f, -.74f), V(.32f, -.56f, -.76f), Ease(aimT)); return c.rotation * (h != null && h.elbow != default ? h.elbow : V(.32f * side, -.50f, -.80f)); }
        /// <summary>A hand at work on the gun is held up by an elbow further down and out, so the sleeve stays out of the picture.</summary>
        Vector3 Busy(Vector3 lead, bool at) { To(ref busy, at ? 1 : 0, 5); return lead == default || busy <= 0 ? lead : Vector3.Slerp(lead.normalized, Camera.main.transform.rotation * V(-.58f, -.80f, -.16f), Ease(busy)); }

        void Arms(Transform gadget)
        {
            float run = gait.Run; bool carry = !clipped && !tucked && zipping < .5f; To(ref holdL, free && (def != null || carry || gadget) ? 1 : 0, 5); Arm(1, Mathf.Lerp(-3, -8, run) + gait.Swing * Mathf.Lerp(21, 40, run), Mathf.Lerp(14, 84, run) + (gait.Swing + 1) * 7 * gait.Amount, Mathf.Lerp(7, 13, run), out var swingR, out var foreR, out var poleR); Arm(-1, Mathf.Lerp(-3, -8, run) - gait.Swing * Mathf.Lerp(21, 40, run), Mathf.Lerp(14, 84, run) + (1 - gait.Swing) * 7 * gait.Amount, Mathf.Lerp(7, 13, run), out var swingL, out var foreL, out var poleL);
            if (swim > 0)
            {
                stroke += dt * (.30f + Mathf.Min(avatar.Velocity.magnitude, 2.5f) * .30f); float q = Mathf.Repeat(stroke, 1); Vector3 a = fp ? V(.13f, -.24f, .20f) : V(.18f, 1.24f, .30f), b = fp ? V(.09f, -.15f, .56f) : V(.12f, 1.98f, .10f), c = fp ? V(.44f, -.17f, .30f) : V(.62f, 1.46f, .10f); var k = q < .38f ? Vector3.Lerp(a, b, Ease(q / .38f)) : q < .78f ? Vector3.Slerp(b, c, Ease((q - .38f) / .40f)) : Vector3.Lerp(c, a, Ease((q - .78f) / .22f)); Vector3 W(float side) { var v = V(k.x * side, k.y, k.z); return fp ? Camera.main.transform.position + Quaternion.Euler(0, transform.eulerAngles.y, 0) * v : visual.TransformPoint(v); }
                swingR = Vector3.Lerp(swingR, W(1), wet); swingL = Vector3.Lerp(swingL, W(-1), wet); foreR = foreL = Vector3.Slerp(foreR, transform.rotation * V(0, -.25f, 1), wet);
            }
            if (vault > 0) { var e = avatar.VaultEdge - transform.forward * .22f + Vector3.up * .02f; swingR = Vector3.Lerp(swingR, e + transform.right * .24f, vault); swingL = Vector3.Lerp(swingL, e - transform.right * .24f, vault); foreR = foreL = Vector3.Slerp(foreR, transform.rotation * V(0, .1f, 1), vault); }
            // the right hand
            bool bolt = gun is { RightBusy: true }; { var want = bolt ? gun.Right - def.right.pos - gripR : Vector3.zero; nudgeR = Vector3.Lerp(nudgeR, want, 1 - Mathf.Exp(-(bolt ? 26 : 15) * dt)); if (bolt) pinchR.pos = def.right.pos; }
            float up = Ease(raise) * armed; var bent = visual.rotation * (chestQ * (longGun ? Vector3.Slerp(V(.42f, -.80f, -.42f), V(.62f, -.78f, -.10f), up) : V(.34f, -.92f, -.20f))); if (swim > 0 || vault > 0) poleR = poleL = Vector3.zero; Vector3 Pole(Vector3 own, float s) => own == Vector3.zero ? visual.rotation * V(.55f * s, -1, -.30f) : own.normalized;
            Hand(R, FR, nowR, def != null ? holder : null, bolt ? pinchR : def?.right, cfg.relaxedRight, armed, swingR, nudgeR, def != null && armed > .02f ? longGun || up > .001f && !blade ? Vector3.Slerp(Pole(poleR, 1), bent.normalized, longGun ? armed : up) : Pole(poleR, 1) : Pole(poleR, 1), Lead(def?.right, 1), fp ? .30f : .10f, Mirror(Fing), Mirror(Palm), foreR, visual.rotation * Vector3.left);
            // the left hand
            var hold = gadget ? cfg.trackerHand : carry ? cfg.torchHand : def?.left; bool onGun = def is { left: { fingers: { Length: > 0 } } } && !carry && !gadget; if (onGun) { var want = working ? gun.Left - def.left.pos - (gun.Pinch || gun.Grab ? grip : Vector3.zero) : Vector3.zero; nudge = Vector3.Lerp(nudge, want, 1 - Mathf.Exp(-(gun.Pinch || gun.Grab ? 34 : 18) * dt)); if (working && (gun.Pinch || gun.Grab)) { hold = gun.Grab ? grab : pinch; hold.pos = def.left.pos; } } else { nudge = Vector3.zero; if (!gadget && !carry) hold = null; }
            if (zipping > 0) { swingL = Vector3.Lerp(swingL, avatar.ZipGrip + Vector3.down * .30f, zipping); poleL = Vector3.zero; } var out2 = visual.rotation * (chestQ * V(-.42f, -.90f, -.12f));
            Hand(L, FL, nowL, zipping > 0 ? null : gadget ? gadget : carry ? torch : onGun && armed > .1f ? holder : null, hold, cfg.relaxedLeft, holdL, swingL, onGun ? nudge : Vector3.zero, zipping > 0 || gadget || carry || onGun ? out2 : Pole(poleL, -1), Busy(Lead(gadget || carry ? hold : def?.left, -1), onGun && working && (gun.Pinch || gun.Grab)), fp ? .34f : .14f, Fing, Palm, foreL, visual.rotation * Vector3.right);
            if (def != null) { Vector3 Tip(PoseRig.Bone[] f, int i) => f[i].t.position + (f[i].t.position - f[i - 1].t.position) * .35f; var tips = (Tip(FL, 2) + Tip(FL, 5)) * .5f; gun?.Follow(tips); grip = Vector3.Lerp(grip, holder.InverseTransformPoint(tips) - holder.InverseTransformPoint(L[2].t.position), .4f); gripR = Vector3.Lerp(gripR, holder.InverseTransformPoint((Tip(FR, 2) + Tip(FR, 5)) * .5f) - holder.InverseTransformPoint(R[2].t.position), .4f); }
            float wink = Mathf.Repeat(Time.time * .27f + transform.GetInstanceID() * .13f, 1); rig.Rotate(lids, headQ * P(wink < .05f ? 46 * Mathf.Sin(wink / .05f * Mathf.PI) : aimT * 9));
        }
    }
}
