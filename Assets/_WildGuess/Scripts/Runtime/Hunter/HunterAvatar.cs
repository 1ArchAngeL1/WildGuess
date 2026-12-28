using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Random = UnityEngine.Random;

namespace WildGuess
{
    /// <summary>Hand-held trackers from the laboratory.</summary>
    public enum Gadget : byte { None, Monkey, Rifle }
    public struct HunterCommand { public Vector3 move; public float yaw, pitch; public bool run, jump; }

    /// <summary>Networked hunter body: walking, looking, and everything that can be done with or to a hunter.</summary>
    [RequireComponent(typeof(CharacterController), typeof(HunterArsenal))]
    public class HunterAvatar : NetworkBehaviour
    {
        /// <summary>Which telescope somebody looks through, and where it points.</summary>
        public struct Scope : INetworkSerializeByMemcpy, IEquatable<Scope> { public sbyte id; public float yaw, pitch; public bool Equals(Scope o) => id == o.id && yaw == o.yaw && pitch == o.pitch; }
        public ModularCharacter modular; public float walkSpeed = 2.35f, runSpeed = 5.6f; public const float EyeHeight = 1.66f, Hanging = 2.12f; const NetworkVariableReadPermission Everyone = NetworkVariableReadPermission.Everyone; const NetworkVariableWritePermission Owner = NetworkVariableWritePermission.Owner;
        readonly NetworkVariable<int> look = new(); readonly NetworkVariable<float> netPitch = new(0, Everyone, Owner); readonly NetworkVariable<bool> netAim = new(false, Everyone, Owner), netTorch = new(true, Everyone, Owner), netZip = new(false, Everyone, Owner); readonly NetworkVariable<Scope> netScope = new(new Scope { id = -1 }, Everyone, Owner); readonly NetworkVariable<byte> nuts = new(), kit = new(); readonly NetworkVariable<Gadget> netGadget = new(Gadget.None, Everyone, Owner); readonly NetworkVariable<float> charge1 = new(), charge2 = new();
        public static HunterAvatar Local { get; private set; } public static readonly List<HunterAvatar> All = new(); public HunterArsenal Arsenal { get; private set; } /// <summary>A hunter whistled. Heard on every machine.</summary>
        public static event Action<HunterAvatar> WhistleHeard; /// <summary>Server only: a banana hit a hunter here.</summary>
        public static event Action<Vector3> Hit; /// <summary>On the hunters' own machines: what somebody found out through a telescope.</summary>
        public static event Action<Huntable, bool> Verdict;
        /// <summary>Out of their depth, on every machine.</summary>
        public bool Swimming { get; private set; } /// <summary>Owner only: 0 fresh, 1 exhausted.</summary>
        public float Tired => wet; /// <summary>Owner only: pulling themselves up on something, 0 to 1.</summary>
        public float Vault => vaultLen > 0 ? vaultT / vaultLen : 0; public bool Vaulting => vaultLen > 0; public Vector3 VaultEdge => vaultTo;
        public Gadget Shown => netGadget.Value; public bool Has(Gadget g) => (kit.Value >> (int)g & 1) != 0; public float Charge(Gadget g) => g == Gadget.Monkey ? charge1.Value : g == Gadget.Rifle ? charge2.Value : 0;
        /// <summary>What the tracker last said, on the owner's machine: a compass bearing, how strong the signal is (0 to 3), and when.</summary>
        public float Bearing { get; private set; } public int Signal { get; private set; } public float ReadAt { get; private set; } = -99;
        /// <summary>Set by the server before spawning.</summary>
        public int LookSeed { get; set; } public bool Piloted { get; set; }
        public float Pitch { get; private set; } public bool Aiming { get; set; } public Vector3 Velocity { get; private set; } public bool FirstPerson => Local == this; public bool TorchOn => netTorch.Value;
        /// <summary>Owner only.</summary>
        public void ToggleTorch() => netTorch.Value = !netTorch.Value;
        public Vector3 Eye => transform.position + Vector3.up * EyeHeight + transform.forward * .10f; public Vector3 AimDir => Quaternion.Euler(Pitch, transform.eulerAngles.y, 0) * Vector3.forward;
        public float SlipLeft => Mathf.Max(0, slipUntil - Time.time); public float SplatLeft => Mathf.Max(0, splatUntil - Time.time); /// <summary>What is on their face, and for how long in all.</summary>
        public Mess Smeared { get; private set; } public float SplatLength => Smeared == Mess.Dung ? GameConfig.Get.dungSeconds : GameConfig.Get.splatSeconds; /// <summary>Seconds left of smelling so bad that flies follow. The sea washes it off.</summary>
        public float StinkLeft => Mathf.Max(0, stinkUntil - Time.time); public float CoffeeLeft => Mathf.Max(0, coffeeUntil - Time.time); public float WhistleWait => Mathf.Max(0, whistleAt - Time.time); public float StudyWait => Mathf.Max(0, studyAt - Time.time); public int Peanuts => nuts.Value; public bool Zipping => netZip.Value; public Vector3 ZipGrip => transform.position + Vector3.up * Hanging; /// <summary>How hard the last landing was, fading quickly.</summary>
        public float Landing { get; private set; } public Scope Looking => netScope.Value;
        CharacterController cc; Vector3 planar; float vy, steps, sent, wet, vaultT, vaultLen, nextRead, drip, strokeAt; float slipUntil, splatUntil, stinkUntil, whiff, yelled, shownBearing = -999, beepAt; AudioSource flies; float coffeeUntil, whistleAt, studyAt, wind, breath, air, top, zipD, zipV; bool grounded = true; int stride; ZipLine line; Huntable subject, trail; float studied, pulse; Vector3 vaultFrom, vaultTo; bool inWater;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { All.Clear(); Local = null; WhistleHeard = null; Hit = null; Verdict = null; }

        void Awake() { cc = GetComponent<CharacterController>(); cc.enabled = false; Arsenal = GetComponent<HunterArsenal>(); }

        public override void OnNetworkSpawn()
        {
            All.Add(this); var bot = GetComponent<HunterBot>(); bot.enabled = IsServer && !Piloted; if (IsServer) { look.Value = LookSeed; Arsenal.Outfit(MatchManager.Instance ? MatchManager.Instance.Rules : MatchRules.Standard); } modular.Roll(look.Value); look.OnValueChanged += Relook; netTorch.OnValueChanged += Clicked; netAim.OnValueChanged += Raised; cc.enabled = IsOwner; last = transform.position; top = last.y;
            if (IsOwner && (!IsServer || Piloted)) { Local = this; gameObject.AddComponent<HunterPlayer>(); HideHead(); }
        }
        public override void OnNetworkDespawn() { All.Remove(this); look.OnValueChanged -= Relook; netTorch.OnValueChanged -= Clicked; netAim.OnValueChanged -= Raised; if (Local == this) Local = null; }
        void Clicked(bool a, bool b) => Sfx.Play(GameConfig.Get.click, transform.position + Vector3.up * 1.3f, .6f, 14); void Raised(bool a, bool b) { if (b && Arsenal.Def != null) Sfx.Play(GameConfig.Get.aim, transform.position + Vector3.up * 1.3f, .4f, 12); }
        void Relook(int a, int b) { modular.Roll(b); if (FirstPerson) HideHead(); }
        /// <summary>In first person you see your own body from the neck down; sleeves and hands are drawn like the gun they hold.</summary>
        void HideHead() { foreach (var s in modular.slots) foreach (var r in s.options) if (s.name is "Sleeves" or "Hands") InHand.Mark(r, true); else if (s.name is not ("Body" or "Legs")) foreach (var q in r.GetComponentsInChildren<Renderer>(true)) q.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly; }

        public static HunterAvatar Nearest(Vector3 p) { HunterAvatar b = null; float d = 1e9f; foreach (var h in All) { float e = (h.transform.position - p).sqrMagnitude; if (e < d) { d = e; b = h; } } return b; }

        // ------------------------------------------------------------ moving (owner only)
        /// <summary>Moves the body straight to a spot.</summary>
        public void Warp(Vector3 p) { cc.enabled = false; transform.position = p + Vector3.up * .04f; cc.enabled = true; planar = Vector3.zero; vy = 0; }
        public void Zip(ZipLine l) { if (Zipping || SlipLeft > 0) return; line = l; zipD = 1.4f; zipV = 4; netZip.Value = true; }

        public void Tick(in HunterCommand c, float dt)
        {
            Pitch = c.pitch; transform.rotation = Quaternion.Euler(0, c.yaw, 0); if (Zipping) { Ride(c, dt); Share(); return; } if (Vaulting) { Climb(dt); Share(); return; }
            bool frozen = MatchManager.Instance && !MatchManager.Instance.HunterFree, down = SlipLeft > 0; var wish = frozen || down ? Vector3.zero : Vector3.ClampMagnitude(c.move, 1) * ((Aiming ? walkSpeed * .68f : c.run ? runSpeed : walkSpeed) * (CoffeeLeft > 0 ? GameConfig.Get.coffeeBoost : 1) * (1 - .5f * Mathf.InverseLerp(.15f, 1.1f, Immersed)));
            if (c.jump && !frozen && !down && Ledge.Find(transform.position, transform.forward, cc.radius, cc.height, .62f, 2.2f, out var top)) { vaultFrom = transform.position; vaultTo = top; vaultT = 0; vaultLen = Ledge.Time(top.y - transform.position.y); cc.enabled = false; Aiming = false; planar = Vector3.zero; VaultRpc(); return; }
            if (Swimming) { Swim(frozen || down ? Vector3.zero : Vector3.ClampMagnitude(c.move, 1), dt); Share(); return; } wet = Mathf.Max(0, wet - dt / 7);
            planar = Vector3.MoveTowards(planar, wish, (cc.isGrounded ? down ? 5 : wish.sqrMagnitude < planar.sqrMagnitude ? 26 : 17 : 9) * dt); if (cc.isGrounded) vy = c.jump && !frozen && !down ? 4.9f : -3; else vy -= 13.5f * dt; if (vy < 0) { float up = Bouncer.Under(transform.position); if (up > 0) vy = up * .92f; }
            cc.Move((planar + Vector3.up * vy) * dt); var p = WorldShape.KeepInside(transform.position); if (p != transform.position) { cc.enabled = false; transform.position = p; cc.enabled = true; } Share();
        }
        /// <summary>Metres of water around the legs.</summary>
        float Immersed { get { var p = transform.position; return p.y > WorldShape.WaterLevel + .3f ? 0 : WorldShape.Depth(p) > 0 ? Mathf.Max(0, WorldShape.Surface(p) - p.y) : 0; } }
        void Climb(float dt) { vaultT += dt; transform.position = Ledge.Path(vaultFrom, vaultTo, Mathf.Clamp01(vaultT / vaultLen)); if (vaultT < vaultLen) return; vaultLen = 0; vy = 0; cc.enabled = true; }
        [Rpc(SendTo.ClientsAndHost)] void VaultRpc() { Sfx.Play(GameConfig.Get.vault, transform.position + Vector3.up * 1.2f, FirstPerson ? .5f : .8f, 24, .08f); }
        /// <summary>Floats on the swell, tires, and is carried back to the island by the current when exhausted or too far out.</summary>
        void Swim(Vector3 wish, float dt)
        {
            var cfg = GameConfig.Get; var p = transform.position; Aiming = false; wet = Mathf.Min(1, wet + dt / cfg.swimSeconds); bool done = wet >= 1; var home = -new Vector3(p.x, 0, p.z).normalized; float coast = WorldShape.Coast(new Vector2(p.x, p.z)); wish = wish * (cfg.hunterSwim * (done ? .3f : 1)) + home * ((done ? 1.9f : 0) + 1.6f * Mathf.InverseLerp(20, 30, coast)); planar = Vector3.MoveTowards(planar, wish, 5 * dt);
            float want = WorldShape.Surface(p) - 1.40f + Mathf.Sin(Time.time * 3.1f) * .03f; vy = Mathf.Clamp(vy + ((want - p.y) * 26 - vy * 7) * dt, -6, 3); cc.Move((planar + Vector3.up * vy) * dt); p = WorldShape.KeepInside(transform.position); if (p != transform.position) { cc.enabled = false; transform.position = p; cc.enabled = true; }
        }
        void Share() { if (Mathf.Abs(netPitch.Value - Pitch) > .7f && Time.time > sent) { netPitch.Value = Pitch; sent = Time.time + .05f; } if (netAim.Value != Aiming) netAim.Value = Aiming; }
        void Ride(in HunterCommand c, float dt)
        {
            zipV = line.Next(zipV, zipD, dt); zipD += zipV * dt; var d = line.Dir(zipD); var p = line.Point(zipD) + Vector3.down * Hanging; cc.enabled = false; transform.position = Vector3.Lerp(transform.position, p, 1 - Mathf.Exp(-20 * dt)); cc.enabled = true; planar = new Vector3(d.x, 0, d.z) * (zipV * .7f); vy = 0; if (c.jump && zipD > 3 || zipD > line.Length - 1.6f) { netZip.Value = false; vy = c.jump ? 3.5f : 0; }
        }

        // ------------------------------------------------------------ whistle, peanuts, coffee
        /// <summary>Owner only. Wild monkeys nearby stop and stare. Players have to copy them, or stand out.</summary>
        public void Whistle() { if (WhistleWait > 0 || SlipLeft > 0 || MatchManager.Instance && !MatchManager.Instance.HunterFree) return; whistleAt = Time.time + GameConfig.Get.whistleWait; WhistleRpc(); }
        [Rpc(SendTo.Server)] void WhistleRpc() { WhistledRpc(); Noise.Whistle(transform.position); }
        [Rpc(SendTo.ClientsAndHost)] void WhistledRpc() { Sfx.Play(GameConfig.Get.whistle, transform.position + Vector3.up * 1.6f, .9f, 60, .02f); WhistleHeard?.Invoke(this); }
        /// <summary>Server only.</summary>
        public bool TakePeanuts() { if (nuts.Value >= 3) return false; nuts.Value++; return true; } public void Coffee() => CoffeeRpc();
        [Rpc(SendTo.ClientsAndHost)] void CoffeeRpc() => coffeeUntil = Time.time + GameConfig.Get.coffeeSeconds;
        /// <summary>Owner only: a handful of peanuts. Wild monkeys come running; a player has to decide whether to.</summary>
        public void Scatter() { if (nuts.Value > 0 && SlipLeft <= 0) ScatterRpc(AimDir); }
        [Rpc(SendTo.Server)] void ScatterRpc(Vector3 dir) { if (nuts.Value == 0) return; nuts.Value--; var to = Eye + dir.normalized * 9; if (Physics.Raycast(Eye, dir, out var h, 9, Layers.World)) to = h.point - dir.normalized * .3f; if (Physics.Raycast(to + Vector3.up * .3f, Vector3.down, out h, 40, Layers.World)) to = h.point; ScatteredRpc(to); Noise.Treat(to); }
        [Rpc(SendTo.ClientsAndHost)] void ScatteredRpc(Vector3 p) { Sfx.Play(GameConfig.Get.throwit, Eye, .5f, 18); Sfx.Play(GameConfig.Get.casings, p, .5f, 26, .2f); Fx.Nuts(p + Vector3.up * .3f); }

        // ------------------------------------------------------------ trackers
        /// <summary>Server only.</summary>
        public void Equip(Gadget g) { kit.Value |= (byte)(1 << (int)g); (g == Gadget.Monkey ? charge1 : charge2).Value = 1; GadgetRpc(g); }
        [Rpc(SendTo.Owner)] void GadgetRpc(Gadget g) { if (!Piloted && IsServer) return; netGadget.Value = g; Sfx.Ui(GameConfig.Get.trackeron, .6f); }
        /// <summary>Owner only: takes the next tracker out, or puts it away.</summary>
        public void NextGadget() { var g = Shown; for (int i = 0; i < 3; i++) { g = (Gadget)(((int)g + 1) % 3); if (g == Gadget.None || Has(g)) break; } Show(g); }
        public void Show(Gadget g) { if (g == Shown) return; netGadget.Value = g; Sfx.Play(g == Gadget.None ? GameConfig.Get.click : GameConfig.Get.trackeron, transform.position + Vector3.up * 1.3f, .5f, 14); }
        void Track(float dt)
        {
            var g = Shown; if (g == Gadget.None || !Has(g) || MatchManager.Instance is not { Phase: Phase.Hunt } mm) return; var cfg = GameConfig.Get; var c = g == Gadget.Monkey ? charge1 : charge2; c.Value = Mathf.Max(0, c.Value - dt / cfg.trackerBattery); sway += dt; if (c.Value <= 0) { kit.Value &= (byte)~(1 << (int)g); FlatRpc(); return; } if (Time.time < nextRead) return; nextRead = Time.time + cfg.trackerEvery;
            Vector3 to; int bars; float off; bool pulse = (tick = (tick + 1) % 3) == 0; if (g == Gadget.Monkey)
            {
                if (!trail || trail.IsDown || !trail.IsSpawned) { trail = null; float best = 1e9f; foreach (var h in mm.Hidden) { float d = (h.transform.position - transform.position).sqrMagnitude; if (d < best) { best = d; trail = h; } } } if (!trail) { ReadingRpc(0, 0); return; }
                to = trail.transform.position; bars = trail.TryGetComponent<MonkeyAvatar>(out var m) && m.Mode == MoveMode.Swim ? 0 : Bars(to); off = cfg.monkeyError; if (pulse) trail.TrackedRpc();       // water swallows the signal
            }
            else { var r = Item.Rifle; if (!r || r.Sunk) { ReadingRpc(0, 0); return; } to = r.transform.position; bars = Bars(to); off = cfg.rifleError; }
            var way = to - transform.position; way.y = 0; off *= Mathf.Lerp(2.4f, 1, Mathf.InverseLerp(3, 12, way.magnitude)); ReadingRpc(Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg + Mathf.Clamp(Mathf.PerlinNoise(sway * .16f, NetworkObjectId % 97 + .37f) * 2.4f - 1.2f, -1, 1) * off, bars);
        }
        float sway; int tick; int Bars(Vector3 to) { float d = Vector3.Distance(to, transform.position); return d < 22 ? 3 : d < 55 ? 2 : 1; }
        [Rpc(SendTo.Owner)] void ReadingRpc(float bearing, int bars) { if (Time.time - ReadAt > 3 || Signal == 0) shownBearing = bearing; Bearing = bearing; Signal = bars; ReadAt = Time.time; }
        /// <summary>Owner only: how far to turn to face the dot, in degrees. Negative is left.</summary>
        public float Turn => Mathf.DeltaAngle(transform.eulerAngles.y, shownBearing); /// <summary>When the tracker last beeped: the dot flashes with the sound, and both come faster the closer it is.</summary>
        public float PingAt { get; private set; } = -99;
        void Needle(float dt)
        {
            if (Shown == Gadget.None || Time.time - ReadAt > 3) return; shownBearing = Mathf.LerpAngle(shownBearing, Bearing, 1 - Mathf.Exp(-4 * dt)); if ((beepAt -= dt) > 0) return; beepAt = Signal switch { 3 => .65f, 2 => 1.25f, 1 => 2.1f, _ => 2.6f }; PingAt = Time.time; Sfx.Play(Signal > 0 ? GameConfig.Get.beep : GameConfig.Get.nosignal, transform.position + Vector3.up * 1.3f, .30f, 14, 0);
        }
        [Rpc(SendTo.Owner)] void FlatRpc() { if (!Piloted && IsServer) return; netGadget.Value = Gadget.None; Signal = 0; Sfx.Ui(GameConfig.Get.nosignal, .6f); Flat?.Invoke(); } public event Action Flat;

        // ------------------------------------------------------------ what monkeys do to hunters (server only)
        public void Splat(MonkeyAvatar by, Mess what) { if (SplatLeft > SplatLength - .6f) return; SplatRpc(what, (byte)Random.Range(0, 6)); Hit?.Invoke(transform.position); if (by) by.GloatRpc(); if (MatchManager.Instance) MatchManager.Instance.HunterHit(by, what); }
        [Rpc(SendTo.ClientsAndHost)] void SplatRpc(Mess what, byte roll)
        {
            var c = GameConfig.Get; Smeared = what; splatUntil = Time.time + SplatLength; if (what == Mess.Dung) stinkUntil = Time.time + c.stinkSeconds; if (FirstPerson) Sfx.Ui(what == Mess.Dung ? c.squelch : c.splat, .7f); Yell(what == Mess.Dung || roll < 3 ? (roll % 3) switch { 0 => c.scream1, 1 => c.scream2, _ => c.scream3 } : roll % 2 == 0 ? c.yelp1 : c.yelp2);
        }
        /// <summary>Everybody nearby hears how this hunter feels about it. One scream at a time.</summary>
        void Yell(AudioClip c) { if (Time.time < yelled || !c) return; yelled = Time.time + c.length * .9f; Sfx.Play(c, Eye, 1, 70, .06f); }
        void Stinks(float dt)
        {
            float left = StinkLeft; if (Swimming && left > 0) { stinkUntil = 0; left = 0; } if (left <= 0) { if (flies) flies.Stop(); return; } if (!flies) { flies = new GameObject("Flies").AddComponent<AudioSource>(); flies.transform.SetParent(transform, false); flies.transform.localPosition = Vector3.up * 1.6f; flies.clip = GameConfig.Get.flies; flies.loop = true; flies.spatialBlend = 1; flies.rolloffMode = AudioRolloffMode.Linear; flies.minDistance = 1; flies.maxDistance = 20; flies.dopplerLevel = 0; }
            if (!flies.isPlaying) flies.Play(); flies.volume = Mathf.Clamp01(left * .5f) * (FirstPerson ? .16f : .55f) * Settings.Effects; if ((whiff -= dt) < 0) { whiff = .55f; Fx.Stink(transform.position + Vector3.up * (FirstPerson ? 1.15f : 1.55f)); }
        }
        public void Slip() { if (SlipLeft > 0) return; SlipRpc(); Hit?.Invoke(transform.position); }
        [Rpc(SendTo.ClientsAndHost)] void SlipRpc() { slipUntil = Time.time + GameConfig.Get.slipSeconds; Sfx.Play(GameConfig.Get.slip, transform.position + Vector3.up, .9f, 40); Yell(Random.value < .5f ? GameConfig.Get.yelp1 : GameConfig.Get.yelp2); Aiming = false; }

        // ------------------------------------------------------------ telescope
        /// <summary>Owner only: tells everybody where the telescope points. -1 puts it down.</summary>
        public void Point(int telescope, float yaw = 0, float pitch = 0) { var s = new Scope { id = (sbyte)telescope, yaw = yaw, pitch = pitch }; if (!s.Equals(netScope.Value)) netScope.Value = s; }
        /// <summary>Owner only, a few times a second while one monkey stays in the middle of the lens.</summary>
        [Rpc(SendTo.Server)] public void StudyRpc(NetworkObjectReference who)
        {
            if (netScope.Value.id < 0 || Time.time < studyAt || !who.TryGet(out var o) || !o.TryGetComponent<Huntable>(out var h) || h.IsDown) return; if (h != subject || Time.time - pulse > .8f) { subject = h; studied = 0; } else studied += Time.time - pulse; pulse = Time.time; if (h.Quarry) h.WatchedRpc(); if (studied < GameConfig.Get.studySeconds - .35f) return;
            subject = null; studyAt = Time.time + 18; foreach (var x in All) if (x) x.VerdictRpc(who, h.Quarry, x == this);
        }
        [Rpc(SendTo.Owner)] void VerdictRpc(NetworkObjectReference who, bool player, bool mine) { if (mine) studyAt = Time.time + 18; if (!FirstPerson || !who.TryGet(out var o)) return; var h = o.GetComponent<Huntable>(); h.Mark(player); Verdict?.Invoke(h, player); Sfx.Ui(player ? GameConfig.Get.hit : GameConfig.Get.clink, .6f); }

        // ------------------------------------------------------------ what everybody hears
        /// <summary>Splashes, rings on the water and strokes, the same on every machine.</summary>
        void Water(Vector3 p, float dt, GameConfig c)
        {
            bool near = p.y < WorldShape.WaterLevel + .3f; float deep = near ? WorldShape.Depth(p) : 0, surface = near ? WorldShape.Surface(p) : -9; Swimming = near && deep > (Swimming ? 1.22f : 1.34f) && p.y < surface - 1.05f; bool wade = near && deep > .02f && p.y < surface - .03f; if (wade && !inWater && Velocity.y < -2.5f) Fx.Splash(new Vector3(p.x, surface, p.z), Mathf.InverseLerp(-2, -9, Velocity.y) * 1.2f + .4f); inWater = wade; if (!wade) return;
            float sp = new Vector2(Velocity.x, Velocity.z).magnitude; if ((drip -= dt) < 0) { drip = .05f; WaterRipples.Stamp(p + Velocity * .05f, Swimming ? .42f : .26f, .012f + Mathf.Min(sp, 5) * .011f); } if (Swimming && sp > .5f && (strokeAt -= dt) < 0) { strokeAt = 1.05f; Sfx.Play(c.stroke, p + Vector3.up * 1.3f, FirstPerson ? .4f : .6f, 30, .1f); }
        }

        /// <summary>Feet on something solid, as seen on this machine.</summary>
        public bool Grounded => grounded;
        Vector3 last; void Update()
        {
            if (!IsSpawned) return; float dt = Time.deltaTime; if (IsServer) Track(dt); if (IsOwner) Needle(dt); Stinks(dt); if (!IsOwner) { Pitch = Mathf.LerpAngle(Pitch, netPitch.Value, 1 - Mathf.Exp(-14 * dt)); Aiming = netAim.Value; } var p = transform.position; var c = GameConfig.Get;
            if (dt > 0) { var v = (p - last) / dt; last = p; if (v.magnitude < 25) Velocity = Vector3.Lerp(Velocity, v, 1 - Mathf.Exp(-14 * dt)); } Landing = Mathf.MoveTowards(Landing, 0, dt * 3.2f); if (Zipping) { grounded = false; top = p.y; return; } Water(p, dt, c); if (Swimming) { grounded = true; air = 0; top = p.y; steps = 0; return; }
            bool floor = Physics.CheckSphere(p + Vector3.up * .12f, .24f, Layers.World); air = floor ? 0 : air + dt; if (!grounded) top = Mathf.Max(top, p.y); float near = FirstPerson ? .45f : .8f;
            if (grounded && air > .06f) { grounded = false; top = p.y; if (Velocity.y > 1.6f) { Sfx.Play(c.jump, p + Vector3.up * 1.4f, near, 26, .10f); Sfx.Play(c.gear, p + Vector3.up, near * .7f, 18, .1f); } }
            else if (!grounded && floor && Velocity.y < 1) { grounded = true; float fall = top - p.y; steps = 0; if (fall > .25f) { float k = Mathf.Clamp01(fall / 2.5f); Landing = Mathf.Max(.25f, k); Sfx.Play(Footing.Step(p), p, near, 30, .1f); Sfx.Play(c.thud, p, near * Mathf.Lerp(.5f, 1.2f, k), 32, .1f); Sfx.Play(c.gear, p + Vector3.up, near * .8f, 20, .1f); } }
            float sp = new Vector2(Velocity.x, Velocity.z).magnitude; bool run = sp > 3.9f; if (grounded && sp > .25f) steps += sp / HunterGait.Stride(sp) * 2 * dt; if (steps > 1) { steps -= 1; stride++; Sfx.Play(Footing.Step(p), p, FirstPerson ? run ? .34f : .24f : run ? .62f : .45f, run ? 30 : 22, .14f); if (run && stride % 2 == 0) Sfx.Play(c.gear, p + Vector3.up, FirstPerson ? .12f : .22f, 14, .15f); }
            wind = Mathf.Clamp(wind + (run ? dt : -dt * 1.1f), 0, 7); if (wind > 3 && (breath -= dt) < 0) { breath = run ? 1.15f : 1.45f; Sfx.Play(c.breath, p + Vector3.up * 1.6f, near * Mathf.InverseLerp(2, 7, wind) * .7f, 16, .08f); }
        }
    }
}
