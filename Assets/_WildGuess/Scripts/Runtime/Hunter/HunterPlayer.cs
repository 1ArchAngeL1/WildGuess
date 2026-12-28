using UnityEngine;

namespace WildGuess
{
    /// <summary>First-person controls for the local hunter: moving, aiming, picking things up, whistling and using telescopes.</summary>
    [DefaultExecutionOrder(20)]
    public class HunterPlayer : MonoBehaviour
    {
        HunterAvatar av; Camera cam; float yaw, pitch, fov = 68, kick, eyeY, dip, fall, pulse, gaze; IInteractable focus; Telescope scopeUse; Huntable subject; float zoom = .5f, wheelAt, held, lungs = 1, swayT, tired; bool gasping; IInteractable holding; static readonly Collider[] near = new Collider[24];
        public string Prompt => scopeUse || focus is not MonoBehaviour b || !b ? null : focus.Prompt; public bool OnTelescope => scopeUse; /// <summary>Looking through the scope of a rifle.</summary>
        public bool Scoped { get; private set; } /// <summary>Breath left for holding the scope still, and how far something held down has come.</summary>
        public float Lungs => lungs; public float Held => holding is IHold h && h.Seconds > 0 ? Mathf.Clamp01(held / h.Seconds) : 0; public float Magnify => 68 / Mathf.Max(1, fov); /// <summary>How far the sway has pushed the view, in degrees.</summary>
        Vector2 drift; float lunge; HunterAnimator body; public float AimT { get; private set; } /// <summary>The monkey in the middle of the lens, and how much of the time needed has been spent watching it.</summary>
        public Huntable Subject => subject; public float Studied => Mathf.Clamp01(gaze / GameConfig.Get.studySeconds);

        void Start() { av = GetComponent<HunterAvatar>(); cam = Camera.main; yaw = transform.eulerAngles.y; eyeY = transform.position.y; }
        void OnDestroy() { NightSky.Lens = 1; if (scopeUse) scopeUse.Release(); }

        void Update()
        {
            var c = new HunterCommand { yaw = yaw, pitch = pitch }; var ars = av.Arsenal; bool play = GameInput.Playing; var look = play ? Settings.Turned(GameInput.Look.ReadValue<Vector2>()) : Vector2.zero; float dt = Time.deltaTime;
            if (scopeUse)
            {
                scopeUse.Drive(look, play ? GameInput.Zoom.ReadValue<float>() : 0); av.Point(scopeUse.id, scopeUse.Yaw, scopeUse.Pitch); Study(dt); if (av.SlipLeft > 0 || play && (GameInput.Interact.WasPressedThisFrame() || GameInput.Jump.WasPressedThisFrame() || GameInput.Move.ReadValue<Vector2>().magnitude > .5f)) { scopeUse.Release(); scopeUse = null; subject = null; av.Point(-1); } av.Aiming = false; av.Tick(c, dt); return;
            }
            float slow = Mathf.Lerp(1, fov / Settings.View, AimT); yaw += look.x * slow; pitch = Mathf.Clamp(pitch - look.y * slow, -86, 86); kick = Mathf.Lerp(kick, 0, 1 - Mathf.Exp(-7 * dt)); focus = null; av.Aiming = false;
            if (play)
            {
                var s = GameInput.Move.ReadValue<Vector2>(); c.move = Quaternion.Euler(0, yaw, 0) * new Vector3(s.x, 0, s.y); c.run = GameInput.Run.IsPressed() && s.y > .1f; c.jump = GameInput.Jump.WasPressedThisFrame(); bool hands = !av.Swimming && !av.Vaulting; av.Aiming = hands && GameInput.Aim.IsPressed() && ars.Def is { melee: false } && !ars.Reloading && av.SlipLeft <= 0 && !(ars.Def.scope.y > 0 && Time.time - ars.LastShot is > .22f and < 1.2f);        // the head comes up while the hand works the bolt
                if (GameInput.Tracker.WasPressedThisFrame() && hands) av.NextGadget(); if (av.Aiming && av.Shown != Gadget.None) av.Show(Gadget.None); float wheel = GameInput.Zoom.ReadValue<float>(); if (Scoped) { zoom = Mathf.Clamp01(zoom + Mathf.Clamp(wheel, -1, 1) * .25f); c.run = false; }
                if (GameInput.Reload.WasPressedThisFrame()) ars.Reload(); if (GameInput.Swap.WasPressedThisFrame()) ars.Next(1); else if (!Scoped && Mathf.Abs(wheel) > .1f && Time.time > wheelAt) { wheelAt = Time.time + .22f; ars.Next(wheel > 0 ? -1 : 1); } if (GameInput.Slot1.WasPressedThisFrame()) ars.Swap(0); if (GameInput.Slot2.WasPressedThisFrame()) ars.Swap(1); if (GameInput.Slot3.WasPressedThisFrame()) ars.Swap(HunterArsenal.KnifeSlot); if (GameInput.Torch.WasPressedThisFrame()) av.ToggleTorch(); if (GameInput.Whistle.WasPressedThisFrame()) av.Whistle(); if (GameInput.Treat.WasPressedThisFrame()) av.Scatter();
                var d = ars.Def; if (GameInput.Fire.WasPressedThisFrame() && av.Shown != Gadget.None && d is { twoHanded: true }) av.Show(Gadget.None); if (d is { melee: true }) { if (GameInput.Aim.IsPressed() ? ars.Strike(true) : GameInput.Fire.IsPressed() && ars.Strike(false)) lunge = 1; } else if ((GameInput.Fire.WasPressedThisFrame() || d is { automatic: true } && GameInput.Fire.IsPressed() && ars.Current.clip > 0) && ars.TryFire(cam.transform.position, cam.transform.forward, AimT > .7f)) { kick += d.recoil; pitch -= d.recoil * .25f; yaw += Random.Range(-.3f, .3f) * d.recoil; }
                if (av.SlipLeft <= 0 && hands && !Scoped) focus = Find(); if (Prompt != null && focus is IHold { Seconds: > 0 } work) { if (GameInput.Interact.IsPressed() && (holding == focus || GameInput.Interact.WasPressedThisFrame())) { if (holding != focus) { holding = focus; held = 0; } held += dt; work.Working(av.NetworkObject, dt); if (held >= work.Seconds) { focus.Interact(av); holding = null; } } else holding = null; }
                else { holding = null; if (Prompt != null && GameInput.Interact.WasPressedThisFrame()) { if (focus is Telescope t) { scopeUse = t; t.Use(); } else focus.Interact(av); } }
            }
            Breathe(dt, play); c.yaw = yaw; c.pitch = pitch; av.Tick(c, dt);
        }

        /// <summary>Through a strong scope every breath shows. Holding it keeps the cross still for a few seconds.</summary>
        void Breathe(float dt, bool play)
        {
            bool still = Scoped && play && GameInput.Run.IsPressed() && !gasping; if (still && lungs >= .98f) Sfx.Ui(GameConfig.Get.hold, .5f); lungs = Mathf.Clamp01(lungs + dt * (still ? -.27f : .20f)); if (lungs <= 0) { gasping = true; Sfx.Ui(GameConfig.Get.breath, .5f); } if (gasping && lungs > .45f) gasping = false;
            tired = Mathf.MoveTowards(tired, still ? .06f : gasping ? 2 : 1, dt * 4); swayT += dt; var to = Scoped ? new Vector2(Mathf.Sin(swayT * .9f) * .34f + Mathf.Sin(swayT * 2.3f) * .10f, Mathf.Sin(swayT * 1.35f + 1) * .26f + Mathf.Sin(swayT * 3.1f) * .06f) * tired * (av.Velocity.sqrMagnitude > .3f ? 2.4f : 1) : Vector2.zero; drift = Vector2.Lerp(drift, to, 1 - Mathf.Exp(-10 * dt));
        }

        /// <summary>What the player looks at, or something small lying right beside or inside it.</summary>
        IInteractable Find()
        {
            if (!Physics.SphereCast(cam.transform.position, .12f, cam.transform.forward, out var hit, 2.9f, Layers.InteractMask, QueryTriggerInteraction.Collide)) return null; var f = hit.collider.GetComponentInParent<IInteractable>(); if (f is Item && f.Prompt != null) return f;
            int n = Physics.OverlapSphereNonAlloc(hit.point, .5f, near, 1 << Layers.Interact, QueryTriggerInteraction.Collide); IInteractable best = f?.Prompt != null ? f : null; float top = 9; for (int i = 0; i < n; i++) { var it = near[i].GetComponentInParent<IInteractable>(); if (it is not (Item or Loot) || it.Prompt == null) continue; float d = Vector3.Angle(cam.transform.forward, near[i].bounds.center - cam.transform.position); if (d < 22 && d < top * 3) { top = d / 3; best = it; } } return best;
        }

        /// <summary>Keep one monkey in the middle of the lens long enough and it becomes clear whether it is wild.</summary>
        void Study(float dt)
        {
            var o = cam.transform; Huntable best = null; if (av.StudyWait <= 0) { float top = cam.fieldOfView * .16f; foreach (var m in MonkeyAvatar.All) { if (!m || m.Hunt.IsDown) continue; var d = m.Hunt.Centre - o.position; float a = Vector3.Angle(o.forward, d); if (a < top && !Physics.Linecast(o.position, m.Hunt.Centre, Layers.World)) { top = a; best = m.Hunt; } } }
            if (best != subject) { subject = best; gaze = 0; pulse = 0; } if (!subject) return; gaze += dt; if ((pulse -= dt) < 0) { pulse = .25f; av.StudyRpc(subject.NetworkObject); }
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime; NightSky.Lens = scopeUse ? 1.7f : Scoped ? 2.2f : 1; if (scopeUse) { scopeUse.Look(cam); AimT = 0; Scoped = false; return; } var d = av.Arsenal.Def; AimT = Mathf.MoveTowards(AimT, av.Aiming ? 1 : 0, dt * (d is { scope: { y: > 0 } } ? 3.6f : 5.5f)); Scoped = d != null && d.scope.y > 0 && AimT > .90f && av.Aiming; bool zip = av.Zipping || av.Vaulting; float motion = Settings.Motion;
            if (!body) body = GetComponent<HunterAnimator>(); var gait = body.Gait; float step = gait.Phase * Mathf.PI * 2, amp = zip ? 0 : gait.Amount * Mathf.Lerp(.017f, .030f, gait.Run) * (1 - AimT * .75f) * motion; lunge = Mathf.MoveTowards(lunge, 0, dt * 3.4f); float hit = Mathf.Sin(lunge * Mathf.PI) * motion; eyeY = Mathf.Lerp(eyeY, transform.position.y, 1 - Mathf.Exp(-(zip ? 40 : 18) * dt)); if (Mathf.Abs(eyeY - transform.position.y) > .8f) eyeY = transform.position.y;
            dip = Mathf.Lerp(dip, av.Landing, 1 - Mathf.Exp(-20 * dt)); fall = Mathf.MoveTowards(fall, av.SlipLeft > .4f ? 1 : 0, dt * (av.SlipLeft > .4f ? 4.5f : 2.6f)); float f = Mathf.SmoothStep(0, 1, fall);
            var p = new Vector3(transform.position.x, eyeY, transform.position.z) + Vector3.up * (Mathf.Lerp(HunterAvatar.EyeHeight, .42f, f) + Mathf.Cos(step * 2 - .3f) * amp - dip * .16f) + transform.right * (Mathf.Cos(step) * amp * .75f) + transform.forward * (.10f - .5f * f + hit * .05f);
            float wide = Settings.View; float want = Mathf.Lerp(wide + (av.Zipping ? 10 : av.CoffeeLeft > 0 ? 5 : 0), d != null ? d.aimFov : 50, Mathf.SmoothStep(0, 1, AimT)); if (Scoped) { want = Mathf.Lerp(d.scope.y, d.scope.x, zoom); fov = Mathf.Lerp(Mathf.Min(fov, d.scope.y), want, 1 - Mathf.Exp(-12 * dt)); } else fov = Mathf.Lerp(Mathf.Max(fov, AimT > 0 && d != null ? Mathf.Min(d.aimFov, wide) : 0), want, AimT > 0 ? 1 : 1 - Mathf.Exp(-9 * dt)); cam.transform.SetPositionAndRotation(p, Quaternion.Euler(pitch - kick * (Scoped ? .5f : 1) - 52 * f + dip * 3 * motion + drift.y + (av.Vaulting ? Mathf.Sin(av.Vault * Mathf.PI) * 11 * motion : 0), yaw + drift.x, -Mathf.Cos(step) * amp * 14 + Mathf.Sin(f * Mathf.PI) * 14 + (av.Vaulting ? Mathf.Sin(av.Vault * Mathf.PI) * -5 * motion : av.Swimming ? Mathf.Sin(Time.time * 1.3f) * 1.6f * motion : 0))); cam.fieldOfView = fov; cam.nearClipPlane = .04f;
        }
    }
}
