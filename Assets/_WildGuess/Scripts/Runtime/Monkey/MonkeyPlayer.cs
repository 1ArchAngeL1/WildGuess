using UnityEngine;

namespace WildGuess
{
    /// <summary>Local player's controls and orbit camera for a monkey.</summary>
    [DefaultExecutionOrder(20)]
    public class MonkeyPlayer : MonoBehaviour
    {
        MonkeyAvatar av; Camera cam; float yaw, pitch = 14, dist = 4, height = .7f, rush, still, look; Vector3 pivot, shown; IMonkeyUse focus; HunterAvatar whistler; static readonly Collider[] near = new Collider[24]; public Grip Target { get; private set; }
        /// <summary>Where the leap marker belongs, moving smoothly between branches.</summary>
        public Vector3 TargetPoint => shown; public string Prompt => focus is MonoBehaviour b && b ? focus.PromptFor(av) : null;
        /// <summary>Seconds left of the hunter's whistle, while the wild monkeys stand and stare.</summary>
        public float Whistled { get; private set; } /// <summary>Did this player stop in time?</summary>
        public bool Holding => still > .15f; /// <summary>Seconds left of the feeling that somebody has a telescope on you.</summary>
        public float Watched { get; private set; } public bool Prime => av && av.Motor.Prime; IMonkeyUse holding; float held, chip; /// <summary>How far something held down has come.</summary>
        public float Held => holding is IHold h && h.Seconds > 0 ? Mathf.Clamp01(held / h.Seconds) : 0; /// <summary>Seconds left of the warning that a tracker is reading the chip in this monkey.</summary>
        public float Tracked => chip; void Scent() { if (chip <= 0) Sfx.Ui(GameConfig.Get.beep, .35f); chip = 4.5f; }

        void Start()
        {
            av = GetComponent<MonkeyAvatar>(); cam = Camera.main; yaw = transform.eulerAngles.y; pivot = transform.position + Vector3.up; av.Motor.Swished += Swish; av.Motor.Refused += Weary; av.Hunt.Watched += Feel; av.Hunt.Tracked += Scent; HunterAvatar.WhistleHeard += Hear;
        }
        void OnDestroy() { SeeThrough(Vector3.zero, 0); HunterAvatar.WhistleHeard -= Hear; if (av) { av.Motor.Swished -= Swish; av.Motor.Refused -= Weary; av.Hunt.Watched -= Feel; av.Hunt.Tracked -= Scent; } }
        /// <summary>Seconds left of the answer to a leap that was too much.</summary>
        public float Weak { get; private set; } void Weary() { if (Weak < 1.2f) Sfx.Ui(GameConfig.Get.pant, .5f); Weak = 1.6f; }
        void Swish() { rush = 1; Sfx.Play(GameConfig.Get.whoosh, transform.position, .35f + av.Motor.Flow * .12f, 12, .05f); } void Feel() => Watched = 1.2f;
        void Hear(HunterAvatar h) { if (Vector3.Distance(h.transform.position, transform.position) < GameConfig.Get.whistleRadius) { whistler = h; Whistled = GameConfig.Get.whistleHold; } }
        static readonly int focusId = Shader.PropertyToID("_WGFocus");
        /// <summary>Thins out leaves in front of this point, on this screen only.</summary>
        public static void SeeThrough(Vector3 p, float radius) => Shader.SetGlobalVector(focusId, new Vector4(p.x, p.y, p.z, radius));

        float urge;          // pressed in the middle of a jump: it waits for the landing
        void Update()
        {
            float dt = Time.deltaTime; if (av.Hunt.IsDown) { Target = default; focus = null; Whistled = Watched = 0; return; } var c = new MonkeyCommand { aim = cam.transform.forward }; var m = av.Motor; Whistled = Mathf.Max(0, Whistled - dt); Watched = Mathf.Max(0, Watched - dt); chip = Mathf.Max(0, chip - dt); Weak = Mathf.Max(0, Weak - dt);
            if (GameInput.Playing)
            {
                var l = Settings.Turned(GameInput.Look.ReadValue<Vector2>()); yaw += l.x; pitch = Mathf.Clamp(pitch - l.y, -55, 72); var s = GameInput.Move.ReadValue<Vector2>(); c.stick = s; c.move = Vector3.ClampMagnitude(Quaternion.Euler(0, yaw, 0) * new Vector3(s.x, 0, s.y), 1);
                c.run = GameInput.Run.IsPressed(); c.jump = GameInput.Jump.WasPressedThisFrame(); c.held = GameInput.Jump.IsPressed(); c.pull = true; c.drop = GameInput.Drop.WasPressedThisFrame(); if (Prompt != null && focus is IHold { Seconds: > 0 } work) { if (GameInput.Interact.IsPressed() && (holding == focus || GameInput.Interact.WasPressedThisFrame())) { if (holding != focus) { holding = focus; held = 0; } held += dt; c.move = Vector3.zero; work.Working(av.NetworkObject, dt); if (held >= work.Seconds) { focus.Use(av); holding = null; } } else holding = null; }
                else { holding = null; if (GameInput.Interact.WasPressedThisFrame()) { if (Prompt != null) focus.Use(av); else c.mount = true; } }
                if (GameInput.Fire.WasPressedThisFrame()) { if (av.Rifle) av.Toss(cam.transform.forward); else if (av.Bananas > 0 || av.Dung) av.Throw(Mark()); } if (GameInput.Treat.WasPressedThisFrame() || GameInput.Aim.WasPressedThisFrame()) urge = Time.time + 1.3f; if (urge > Time.time && av.Squat()) urge = 0; if (av.Straining) { c.move = Vector3.zero; c.stick = Vector2.zero; c.run = false; } for (int i = 0; i < 5; i++) if (GameInput.Emotes[i].WasPressedThisFrame()) av.Play((Emote)(i + 1));
            }
            c.aim = Quaternion.Euler(Mathf.Clamp(pitch - 14, -50, 40), yaw, 0) * Vector3.forward; m.Tick(c, dt); still = c.move.sqrMagnitude < .01f && !c.jump && av.Seen.sqrMagnitude < .5f ? still + dt : 0; if (Whistled > 0 && Holding && whistler) { m.Face(whistler.transform.position - transform.position, dt); av.Play(Emote.Alert); }       // standing still is enough: the body copies the wild ones
            bool can = !m.Spent && m.Mode is MoveMode.Hang or MoveMode.Branch or MoveMode.Climb; Target = can ? TreeRegistry.FindLeap(transform.position + transform.up * MonkeyMotor.Reach, c.aim, m.Mode == MoveMode.Climb ? null : m.Tree, m.BranchIndex, m.LeapRange) : default;
            if (Target.Valid) shown = (shown - Target.point).sqrMagnitude > 9 ? Target.point : Vector3.Lerp(shown, Target.point, 1 - Mathf.Exp(-22 * dt)); if ((look -= dt) < 0) { look = .1f; focus = m.Mode is MoveMode.Ground or MoveMode.Branch or MoveMode.Hang or MoveMode.Swim ? Find() : null; }
        }

        /// <summary>The nearest thing that can be used, with a preference for what is in front.</summary>
        IMonkeyUse Find()
        {
            var p = transform.position + Vector3.up * .5f; int n = Physics.OverlapSphereNonAlloc(p, 1.5f, near, 1 << Layers.Interact, QueryTriggerInteraction.Collide); IMonkeyUse best = null; float top = 9; for (int i = 0; i < n; i++) { var u = near[i].GetComponentInParent<IMonkeyUse>(); if (u == null || u.PromptFor(av) == null) continue; var d = near[i].ClosestPoint(p) - p; float s = d.magnitude - Vector3.Dot(d.normalized, transform.forward) * .35f - (u is Item ? .5f : 0); if (s < top) { top = s; best = u; } } return best;
        }
        /// <summary>What the middle of the screen points at, not counting this monkey.</summary>
        Vector3 Mark()
        {
            var o = cam.transform.position; var d = cam.transform.forward; float far = 34; foreach (var h in HunterAvatar.All) { var to = h.transform.position + Vector3.up * 1.25f - o; float t = Vector3.Dot(to, d); if (t > 1 && t < 45 && (to - d * t).magnitude < .55f + t * .012f) return h.transform.position + Vector3.up * 1.25f + h.Velocity * (t / GameConfig.Get.throwSpeed); }
            o += d * Mathf.Max(0, Vector3.Dot(transform.position - o, d)); return Physics.Raycast(o, d, out var hit, far, Layers.World) ? hit.point : o + d * far;
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime; var m = av.Motor.Mode; bool hang = m is MoveMode.Hang or MoveMode.Zip; float want = hang ? .75f : m == MoveMode.Climb ? .85f : .62f; height = Mathf.Lerp(height, want, 1 - Mathf.Exp(-5 * dt)); var body = av.Hunt.IsDown ? av.Hunt.Centre + Vector3.up * .25f : transform.position + Vector3.up * height; pivot = Vector3.Lerp(pivot, body, 1 - Mathf.Exp(-(m == MoveMode.Zip ? 26 : 16) * dt)); if ((pivot - transform.position).sqrMagnitude > 25) pivot = transform.position + Vector3.up; rush = Mathf.MoveTowards(rush, 0, dt * 1.6f);
            var q = Quaternion.Euler(pitch, yaw, 0); float d = hang || m == MoveMode.Air ? 4.5f : m == MoveMode.Climb ? 4 : 3.5f; dist = Mathf.Lerp(dist, d, 1 - Mathf.Exp(-3 * dt)); float at = dist; var back = q * Vector3.back; if (Physics.SphereCast(pivot, .2f, back, out var hit, dist, Layers.World)) at = Mathf.Max(.6f, hit.distance); { var e = pivot + back * at; float low = WorldShape.Depth(e) > 0 ? WorldShape.Surface(e) + .22f : -99; if (e.y < low) pivot.y += (low - e.y) * .5f; }
            cam.transform.SetPositionAndRotation(pivot + back * at + q * new Vector3(.25f, .15f, 0), q); cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, (m == MoveMode.Air ? 72 : m == MoveMode.Zip ? 78 : 64) + (Settings.View - 68) * .6f + rush * 9 * Settings.Motion, 1 - Mathf.Exp(-5 * dt)); cam.nearClipPlane = .08f; SeeThrough(av.Hunt.Centre, 1.25f);
        }
    }
}
