using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>What a hunter learns from a hit: something was touched, a player went down, or a wild animal did.</summary>
    public enum Mark : byte { Touch, Player, Wild }

    /// <summary>The two guns a hunter can carry, and the knife on the belt. The server owns ammunition and wounds; the shooter's machine follows the bullets, so what was in the sights is what is hit.</summary>
    public class HunterArsenal : NetworkBehaviour
    {
        public struct Slot : INetworkSerializeByMemcpy, IEquatable<Slot> { public sbyte kind; public byte clip, reserve; public bool Empty => kind < 0; public bool Equals(Slot o) => kind == o.kind && clip == o.clip && reserve == o.reserve; }
        public const int KnifeSlot = 2; static readonly Slot None = new() { kind = -1 }, Blade = new() { kind = WeaponDef.Knife }; readonly NetworkVariable<Slot> a = new(None), b = new(None); readonly NetworkVariable<byte> active = new();
        HunterAvatar av; HunterAnimator hands; float ready, reloadEnd, cutAt = -1; int gunInHand; Coroutine filling; /// <summary>Seconds this reload takes, and how many rounds go in. Known on every machine, so everybody sees the same hands.</summary>
        public float ReloadLength { get; private set; } = 2; public int ReloadRounds { get; private set; } public float LastShot { get; private set; } = -9; public float ReloadT { get; private set; } = 1; public event Action<Mark> HitMark; public event Action Changed;
        /// <summary>The knife: when it was last swung, for how long, which way, and whether it was a stab.</summary>
        public float LastSwing { get; private set; } = -9; public float SwingLength { get; private set; } = .5f; public int SwingCount { get; private set; } public bool Stabbing { get; private set; }

        public Slot Get(int i) => i == 0 ? a.Value : i == 1 ? b.Value : Blade; void Put(int i, Slot s) { if (i == 0) a.Value = s; else if (i == 1) b.Value = s; }
        /// <summary>Held by the player at this machine.</summary>
        public bool Mine => av.FirstPerson; public int ActiveIndex => active.Value; public Slot Current => Get(active.Value); public WeaponDef Def => Current.Empty ? null : GameConfig.Get.weapons[Current.kind]; public bool Reloading => Time.time < reloadEnd;
        public int TotalAmmo { get { int n = 0; for (int i = 0; i < 2; i++) if (!Get(i).Empty) n += Get(i).clip + Get(i).reserve; return n; } }
        /// <summary>The gun in hand, or the one that was put away for the knife.</summary>
        public int GunIndex => active.Value < KnifeSlot ? active.Value : Get(gunInHand).Empty ? 1 - gunInHand : gunInHand;

        void Awake() { av = GetComponent<HunterAvatar>(); hands = GetComponent<HunterAnimator>(); }
        /// <summary>Server only: what every hunter walks out with.</summary>
        public void Outfit(in MatchRules r) { var c = GameConfig.Get; var d = c.weapons[c.startWeapon]; Put(0, new Slot { kind = (sbyte)c.startWeapon, clip = (byte)d.clip, reserve = (byte)Mathf.RoundToInt(c.startReserve * r.AmmoFactor) }); active.Value = 0; }
        public override void OnNetworkSpawn() { a.OnValueChanged += Changed3; b.OnValueChanged += Changed3; active.OnValueChanged += Swapped; }
        public override void OnNetworkDespawn() { a.OnValueChanged -= Changed3; b.OnValueChanged -= Changed3; active.OnValueChanged -= Swapped; }
        void Changed3(Slot x, Slot y) => Changed?.Invoke(); void Swapped(byte x, byte y) { if (x < KnifeSlot) gunInHand = x; reloadEnd = 0; cutAt = -1; ready = Mathf.Max(ready, Time.time + .35f); Sfx.Play(y == KnifeSlot ? GameConfig.Get.knifedraw : GameConfig.Get.draw, transform.position + Vector3.up, .6f, 16); Changed?.Invoke(); }
        void Update() { var d = Def; ReloadT = d == null || !Reloading ? 1 : Mathf.Clamp(1 - (reloadEnd - Time.time) / ReloadLength, 0, .999f); if (cutAt > 0 && Time.time >= cutAt) { cutAt = -1; if (IsOwner && d is { melee: true }) Cut(d); } }

        // ---- owner side
        public void Swap(int to) { if (to != active.Value && !Get(to).Empty) SwapRpc((byte)to); }
        /// <summary>The next thing on the belt: first gun, second gun, knife.</summary>
        public void Next(int step) { for (int i = 1, at = active.Value; i < 3; i++) { at = (at + step + 3) % 3; if (!Get(at).Empty) { Swap(at); return; } } }
        [Rpc(SendTo.Server)] void SwapRpc(byte i) { if (i <= KnifeSlot && !Get(i).Empty) active.Value = i; }

        public void Reload() { var d = Def; if (d == null || d.melee || Reloading || Current.clip >= d.clip || Current.reserve == 0) return; Begin(d); ReloadRpc(); }
        void Begin(WeaponDef d) { ReloadRounds = Mathf.Min(d.clip - Current.clip, Current.reserve); ReloadLength = WeaponRig.ReloadTime(d, ReloadRounds); reloadEnd = Time.time + ReloadLength; }
        [Rpc(SendTo.Server)] void ReloadRpc() { int i = active.Value; var d = Def; if (d == null || d.melee || Current.clip >= d.clip || Current.reserve == 0) return; ReloadShownRpc(); if (filling != null) StopCoroutine(filling); filling = StartCoroutine(Fill(i, d, WeaponRig.ReloadTime(d, Mathf.Min(d.clip - Current.clip, Current.reserve)))); }
        [Rpc(SendTo.NotOwner)] void ReloadShownRpc() { var d = Def; if (d is { melee: false }) Begin(d); }
        System.Collections.IEnumerator Fill(int i, WeaponDef d, float seconds) { yield return new WaitForSeconds(seconds * .94f); if (active.Value != i) yield break; var s = Get(i); int n = Mathf.Min(d.clip - s.clip, s.reserve); s.clip += (byte)n; s.reserve -= (byte)n; Put(i, s); }

        /// <summary>How far off a round can go, in degrees: tiny while aiming, more on the move, in the air and in quick succession.</summary>
        public float Spread(WeaponDef d, bool aimed) { float hot = Mathf.Clamp01(1 - (Time.time - LastShot) / .45f), sp = new Vector2(av.Velocity.x, av.Velocity.z).magnitude, s = aimed ? d.pellets > 1 ? d.spread * .85f : Mathf.Min(d.spread, .5f) * .12f + sp * .03f + (d.automatic ? hot * .45f : hot * .10f) : d.spread + (d.pellets > 1 ? 0 : .15f + .13f * Mathf.Min(sp, 6) + hot * .45f); if (!av.Grounded) s += 1.2f; return av.SplatLeft > 0 ? s + 4.5f : s; }
        bool Able => !(av.SlipLeft > 0 || av.Swimming || av.Vaulting || MatchManager.Instance && !MatchManager.Instance.HunterFree);

        /// <summary>Returns true when a shot went off, or the knife was swung.</summary>
        public bool TryFire(Vector3 eye, Vector3 dir, bool aimed)
        {
            var d = Def; if (d == null || Time.time < ready || Reloading || !Able) return false; if (d.melee) return Strike(false);
            if (Current.clip == 0) { ready = Time.time + .3f; Sfx.Play(GameConfig.Get.dry, transform.position, .6f, 12); int other = 1 - active.Value; if (Current.reserve > 0) Reload(); else if (!Get(other).Empty && Get(other).clip + Get(other).reserve > 0) Swap(other); else Swap(KnifeSlot); return false; }
            ready = Time.time + d.cooldown; float spread = Spread(d, aimed); int seed = UnityEngine.Random.Range(1, int.MaxValue); var muzzle = Muzzle(eye + dir * .7f); Ballistics.Fire(this, Current.kind, eye, dir, spread, seed, muzzle, true); Bang(d, muzzle, dir); FireRpc(eye, dir, spread, seed); return true;
        }

        /// <summary>Swings the knife: quick slashes from the right and the left in turn, or a slower stab that reaches further.</summary>
        public bool Strike(bool stab) { if (Def is not { melee: true } || Time.time < ready || !Able) return false; Swung(stab); ready = LastSwing + SwingLength * .88f; cutAt = LastSwing + SwingLength * (stab ? .36f : .30f); StrikeRpc(stab); return true; }
        void Swung(bool stab) { SwingCount = stab || Time.time - LastSwing > 1.1f ? 0 : SwingCount + 1; Stabbing = stab; LastSwing = Time.time; SwingLength = stab ? .74f : .54f; Sfx.Play(GameConfig.Get.knifeswing, transform.position + Vector3.up * 1.4f, .6f, 18, .1f); }
        [Rpc(SendTo.Server)] void StrikeRpc(bool stab) { cuts = 1; StruckOutRpc(stab); } [Rpc(SendTo.NotOwner)] void StruckOutRpc(bool stab) => Swung(stab);

        /// <summary>The moment the blade passes: whatever skin its arc goes through.</summary>
        void Cut(WeaponDef d)
        {
            var eye = av.Eye; var q = Quaternion.Euler(av.Pitch, transform.eulerAngles.y, 0); float reach = Stabbing ? d.range * 1.25f : d.range, top = 1e9f; HitMesh.Hit best = default; int wide = Stabbing ? 1 : 5;
            for (int i = -wide; i <= wide; i++) for (int j = -2; j <= 2; j++)
                {
                    float x = i * (Stabbing ? 4 : 7.5f), y = j * (Stabbing ? 4 : 7); var way = q * Quaternion.Euler(y, x, 0) * Vector3.forward; float far = Physics.Raycast(eye, way, out var w, reach, Layers.World) ? w.distance : reach; if (!HitMesh.Trace(eye, eye + way * far, out var h)) continue; float s = h.distance + (Mathf.Abs(x) + Mathf.Abs(y)) * .02f; if (s < top) { top = s; best = h; }
                }
            if (best.who) { Fx.Fur(best.point, best.normal); Sfx.Play(GameConfig.Get.knifecut, best.point, .9f, 26, .08f); Landed(best, Current.kind, Stabbing ? q * Vector3.forward : q * new Vector3(SwingCount % 2 == 0 ? -1 : 1, -.1f, .7f).normalized, best.distance); return; }
            if (Physics.Raycast(eye, q * Vector3.forward, out var wall, reach, Layers.World)) { var s = Footing.Of(wall.collider, wall.point); Fx.Impact(wall.point, wall.normal, s, .6f); }
        }

        /// <summary>The end of the barrel as it is seen on this machine.</summary>
        Vector3 Muzzle(Vector3 other) => hands && hands.Muzzle is { } m && !(av.FirstPerson && Physics.Linecast(av.Eye, m, Layers.World)) ? m : other;
        void Bang(WeaponDef d, Vector3 p, Vector3 dir) { Sfx.Play(d.fire, p, 1, 140, .04f); Fx.Muzzle(p, dir); LastShot = Time.time; }

        // ---- hits: pellets that land in the same frame travel together
        readonly Dictionary<Huntable, Blow> landed = new();
        /// <summary>Owner only: one of this hunter's rounds, or the knife, has touched an animal.</summary>
        public void Landed(in HitMesh.Hit h, int kind, Vector3 dir, float far)
        {
            landed.TryGetValue(h.who, out var b); b.kind = (byte)kind; switch (h.zone) { case Zone.Head: b.head++; break; case Zone.Limb: b.limb++; break; case Zone.Tail: b.tail++; break; default: b.body++; break; } if (b.Count == 1 || h.zone is Zone.Head or Zone.Body) { b.part = h.part; b.point = h.point; b.dir = dir; b.far = far; } landed[h.who] = b;
        }
        void LateUpdate() { if (landed.Count == 0) return; foreach (var (who, blow) in landed) if (who && who.IsSpawned) { HitRpc(who.NetworkObject, blow); HitMark?.Invoke(Mark.Touch); } landed.Clear(); }

        int loose, cuts;
        [Rpc(SendTo.Server)] void FireRpc(Vector3 eye, Vector3 dir, float spread, int seed)
        {
            int i = active.Value; var s = Get(i); if (s.Empty || s.kind == WeaponDef.Knife || s.clip == 0) return; s.clip--; Put(i, s); loose = Mathf.Min(80, loose + GameConfig.Get.weapons[s.kind].pellets); ShotRpc((byte)s.kind, eye, dir, spread, seed); Noise.Make(transform.position, 38); if (MatchManager.Instance) MatchManager.Instance.ShotFired();
        }
        [Rpc(SendTo.NotOwner)] void ShotRpc(byte kind, Vector3 eye, Vector3 dir, float spread, int seed) { var p = Muzzle(eye + dir * .8f); Bang(GameConfig.Get.weapons[kind], p, dir); Ballistics.Fire(this, kind, eye, dir, spread, seed, p, false); }

        /// <summary>The server believes a hit only if that many rounds are really on their way, and the animal is within reach.</summary>
        [Rpc(SendTo.Server)] void HitRpc(NetworkObjectReference target, Blow b)
        {
            if (b.kind >= GameConfig.Get.weapons.Length || !target.TryGet(out var o) || !o.TryGetComponent<Huntable>(out var t) || t.IsDown) return; var d = GameConfig.Get.weapons[b.kind]; if (d.melee) { if (cuts == 0) return; cuts = 0; } else { if (b.Count > loose) return; loose -= b.Count; } if (Vector3.Distance(t.transform.position, transform.position) > d.range + 6) return;
            if (!t.Strike(b)) return; bool quarry = t.Quarry; ResultRpc(quarry, RpcTarget.Single(OwnerClientId, RpcTargetUse.Temp)); if (MatchManager.Instance) MatchManager.Instance.Fell(this, t, quarry);
        }
        [Rpc(SendTo.SpecifiedInParams)] void ResultRpc(bool quarry, RpcParams p) { HitMark?.Invoke(quarry ? Mark.Player : Mark.Wild); if (av.FirstPerson) Sfx.Ui(quarry ? GameConfig.Get.hit : GameConfig.Get.wrong); }

        // ---- server side pickups
        public bool Full => !a.Value.Empty && !b.Value.Empty;
        public bool Has(int kind) => kind == WeaponDef.Knife || a.Value.kind == kind || b.Value.kind == kind;

        /// <summary>Takes a weapon. With both slots full it changes places with the gun in hand, which keeps its remaining rounds. Returns what was put down.</summary>
        public Slot Give(int kind, int clip = -1, int reserve = -1)
        {
            var d = GameConfig.Get.weapons[kind]; if (clip < 0) { clip = d.clip; reserve = d.reserve; } var fresh = new Slot { kind = (sbyte)kind, clip = (byte)clip, reserve = (byte)reserve };
            for (int i = 0; i < 2; i++) if (Get(i).kind == kind) { var s = Get(i); s.reserve = (byte)Mathf.Min(150, s.reserve + clip + reserve / 2); Put(i, s); return None; }
            for (int i = 0; i < 2; i++) if (Get(i).Empty) { Put(i, fresh); if (Get(1 - i).Empty) active.Value = (byte)i; return None; }
            int at = GunIndex; var old = Get(at); Put(at, fresh); return old;
        }
        /// <summary>A box refills only the gun in hand, or the one that was put away for the knife.</summary>
        public bool GiveAmmo() { int i = GunIndex; var s = Get(i); if (s.Empty) return false; s.reserve = (byte)Mathf.Min(150, s.reserve + GameConfig.Get.weapons[s.kind].box); Put(i, s); return true; }
    }
}
