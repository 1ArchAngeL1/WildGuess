using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Random = UnityEngine.Random;

namespace WildGuess
{
    /// <summary>Networked monkey body. The owner (a player, or the server for NPCs) moves it; everyone animates it from the same small state.</summary>
    [RequireComponent(typeof(MonkeyMotor), typeof(Huntable))]
    public class MonkeyAvatar : NetworkBehaviour
    {
        struct State : INetworkSerializeByMemcpy { public byte mode, emote, turn, worn; public sbyte branch; public short tree; public bool Same(in State o) => mode == o.mode && worn == o.worn && emote == o.emote && turn == o.turn && branch == o.branch && tree == o.tree; }
        readonly NetworkVariable<State> state = new(default, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner); readonly NetworkVariable<int> look = new(); readonly NetworkVariable<byte> bananas = new(); readonly NetworkVariable<bool> dung = new();

        public static readonly List<MonkeyAvatar> All = new(); public static MonkeyAvatar Local { get; private set; } /// <summary>Server only: somebody is laughing here, and it is catching.</summary>
        public static event Action<MonkeyAvatar> Laughed; [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { All.Clear(); Local = null; Laughed = null; }
        public ModularCharacter modular; public MonkeyMotor Motor { get; private set; } public Huntable Hunt { get; private set; }
        public MoveMode Mode => Hunt.IsDown ? MoveMode.Downed : (MoveMode)state.Value.mode;
        public ClimbTree Tree => IsOwner && IsSpawned ? Motor.Tree : TreeRegistry.Get(state.Value.tree);
        public int Bananas => bananas.Value; /// <summary>Something warm in the right hand, ready to throw.</summary>
        public bool Dung => dung.Value; /// <summary>Owner only: seconds until this monkey can go again.</summary>
        public float DungWait => Mathf.Max(0, nextDung - Time.time); /// <summary>Down in tall grass and hardly moving, so that nobody more than a few steps away can see it.</summary>
        public bool Hidden => Mode == MoveMode.Ground && Seen.sqrMagnitude < 4.5f && WorldShape.Tall(transform.position) > .5f && Emote is Emote.None or Emote.Poop; /// <summary>The drum rifle, while it hangs from this tail.</summary>
        public Item Rifle { get; private set; }
        public Emote Emote => Hunt.IsDown ? Emote.None : (Emote)state.Value.emote; public float EmoteTime => Time.time - emoteAt; public Transform TailTip { get; set; } public Transform Palm { get; set; }
        /// <summary>Out of breath, for everyone to see and hear: players and wild ones alike.</summary>
        public bool Worn => !Hunt.IsDown && state.Value.worn == 1; float puff; /// <summary>Speed as seen on this machine, whoever moves the body.</summary>
        public Vector3 Seen { get; private set; } public float Rise { get; private set; }
        MoveMode heard; float chatter, emoteAt, emoteEnd, nextThrow, nextDung, squatAt = -9; Emote mine; byte turn, heardTurn; GameObject held, lump; int heldKind; Vector3 last; readonly ZipRide zip = new();

        void Awake() { Motor = GetComponent<MonkeyMotor>(); Hunt = GetComponent<Huntable>(); Motor.enabled = false; chatter = Random.Range(4f, 40f); }

        /// <summary>Set by the server before spawning.</summary>
        public int LookSeed { get; set; }
        public bool Piloted { get; set; }

        public override void OnNetworkSpawn()
        {
            All.Add(this); var brain = GetComponent<MonkeyBrain>(); brain.enabled = IsServer && !Piloted; if (IsServer) look.Value = LookSeed;
            modular.Roll(look.Value); look.OnValueChanged += Relook; Motor.enabled = IsOwner; GetComponent<CharacterController>().enabled = IsOwner; last = transform.position;
            if (IsOwner && (!IsServer || Piloted)) { Local = this; gameObject.AddComponent<MonkeyPlayer>(); }
        }
        public override void OnNetworkDespawn() { All.Remove(this); look.OnValueChanged -= Relook; if (Local == this) Local = null; zip.Show(false, default, transform); if (held) Destroy(held); if (lump) Destroy(lump); }
        void Relook(int a, int b) => modular.Roll(b);

        // ------------------------------------------------------------ acting and throwing
        /// <summary>Owner only.</summary>
        public void Play(Emote e) { if (Hunt.IsDown || e == Emote.None || e != Emote.Throw && e != Emote.Laugh && Mode is not (MoveMode.Ground or MoveMode.Branch)) return; if (e == Emote.Alert && mine == Emote.Alert) { emoteEnd = Time.time + .5f; return; } mine = e; turn++; emoteEnd = Time.time + Emotes.Length(e); }
        /// <summary>Owner only: busy squatting, with nothing in the hand yet. Whoever plays this monkey stays where it is meanwhile.</summary>
        public bool Straining => mine == Emote.Poop && !Dung && Time.time - squatAt < 1.4f;
        /// <summary>Owner only: squats, strains, and ends up with something to throw.</summary>
        public bool Squat() { if (Hunt.IsDown || Dung || Rifle || Time.time < nextDung || Mode is not (MoveMode.Ground or MoveMode.Branch)) return false; nextDung = Time.time + GameConfig.Get.dungWait; squatAt = Time.time; Play(Emote.Poop); SquatRpc(); return true; }
        [Rpc(SendTo.Server)] void SquatRpc() { if (!dung.Value && !Hunt.IsDown) StartCoroutine(Strain()); }
        System.Collections.IEnumerator Strain() { yield return new WaitForSeconds(.92f); if (Hunt.IsDown) yield break; if (Emote == Emote.Poop) dung.Value = true; else ShyRpc(); }          // whoever runs off in the middle of it gets nothing
        [Rpc(SendTo.Owner)] void ShyRpc() => nextDung = Time.time + 1.5f; /// <summary>It hit! The one who threw it finds that very funny.</summary>
        [Rpc(SendTo.Owner)] public void GloatRpc() { if (!Hunt.IsDown) { Play(Emote.Laugh); } }
        /// <summary>Owner only: throws what it has, the worst first, so that it lands on a point.</summary>
        public bool Throw(Vector3 at)
        {
            if (Hunt.IsDown || Bananas == 0 && !Dung || Rifle || Emote == Emote.Poop && !Dung || Time.time < nextThrow || Mode is MoveMode.Swim or MoveMode.Vault) return false; nextThrow = Time.time + GameConfig.Get.throwWait; Play(Emote.Throw); var d = at - transform.position; d.y = 0; if (Mode == MoveMode.Ground && Seen.sqrMagnitude < 4 && d.sqrMagnitude > .01f) transform.rotation = Quaternion.LookRotation(d); StartCoroutine(Release(at, Dung)); return true;
        }
        /// <summary>It leaves the hand when the arm whips forward, not before.</summary>
        System.Collections.IEnumerator Release(Vector3 at, bool dirty) { yield return new WaitForSeconds(.17f); if (Hunt.IsDown) yield break; var d = at - transform.position; d.y = 0; var from = transform.position + Vector3.up * .85f + d.normalized * .3f; ThrowRpc(from, FlyingBanana.Aim(from, at, GameConfig.Get.throwSpeed), dirty); }
        /// <summary>Owner only: hurls the drum rifle away.</summary>
        public void Toss(Vector3 dir) { if (!Rifle || Hunt.IsDown || Time.time < nextThrow) return; nextThrow = Time.time + .8f; Play(Emote.Throw); dir.y = Mathf.Max(dir.y, -.2f); Rifle.ThrowRpc(dir.normalized * GameConfig.Get.rifleThrow + Vector3.up * 3.2f); }
        [Rpc(SendTo.Server)] void ThrowRpc(Vector3 from, Vector3 v, bool dirty) { if ((dirty ? !dung.Value : bananas.Value == 0) || Hunt.IsDown || Vector3.Distance(from, transform.position) > 5 || v.magnitude > 60) return; if (dirty) dung.Value = false; else bananas.Value--; ThrownRpc(from, v, dirty); }
        [Rpc(SendTo.ClientsAndHost)] void ThrownRpc(Vector3 from, Vector3 v, bool dirty) { FlyingBanana.Throw(this, from, v, IsServer, dirty); if (dirty) Sfx.Play((NetworkObjectId + (ulong)(Time.time * 3)) % 2 == 0 ? GameConfig.Get.hahaha3 : GameConfig.Get.hahaha2, transform.position + Vector3.up * .6f, .7f, 40, .12f); }
        /// <summary>Server only. False when the monkey already carries all it can.</summary>
        public bool TakeBananas(int n) { int max = GameConfig.Get.bananasCarried; if (Hunt.IsDown || bananas.Value >= max) return false; bananas.Value = (byte)Mathf.Min(max, bananas.Value + n); return true; }
        [Rpc(SendTo.Server)] public void EatRpc() { if (bananas.Value > 0) bananas.Value--; }

        void Update()
        {
            if (!IsSpawned) return; float dt = Time.deltaTime; Rifle = Item.CarriedBy(this); if (dt > 0) { var v = (transform.position - last) / dt; last = transform.position; if (v.magnitude < 40) { Rise = v.y; Seen = Vector3.Lerp(Seen, v, 1 - Mathf.Exp(-12 * dt)); } }
            if (IsOwner)
            {
                Motor.Burden = (Rifle ? GameConfig.Get.rifleSlow : 1) * (Hunt.Wounded ? .78f : 1);
                if (Hunt.IsDown && Motor.Mode != MoveMode.Downed) Motor.KnockDown(); if (Hunt.IsDown) Motor.Tick(default, Time.deltaTime);
                if (mine != Emote.None && (Time.time > emoteEnd || mine != Emote.Throw && (new Vector2(Motor.Velocity.x, Motor.Velocity.z).magnitude > .7f && !(mine == Emote.Poop && Time.time - squatAt < .4f) && Motor.Mode is MoveMode.Ground or MoveMode.Branch || Motor.Mode is MoveMode.Air or MoveMode.Climb or MoveMode.Zip or MoveMode.Swim or MoveMode.Vault))) mine = Emote.None;
                var s = new State { mode = (byte)Motor.Mode, branch = (sbyte)Motor.BranchIndex, tree = (short)(Motor.Tree ? Motor.Tree.id : -1), emote = (byte)mine, turn = turn, worn = (byte)(Motor.Spent ? 1 : 0) }; if (!s.Same(state.Value)) state.Value = s;
            }
            // sounds and leaves come from the shared state, so players and NPCs sound alike too
            var g = GameConfig.Get; if (state.Value.turn != heardTurn) { heardTurn = state.Value.turn; emoteAt = Time.time; Act(g); }
            if (Worn && Mode is not (MoveMode.Swim or MoveMode.Air) && (puff -= dt) < 0) { puff = .92f; Sfx.Play(g.pant, transform.position + Vector3.up * .5f, .55f, 17, .08f); }
            Wet(dt, g); if (Mode != heard)
            {
                if (Mode == MoveMode.Vault) Sfx.Play(g.vault, transform.position, .35f, 16, .1f); if (Mode == MoveMode.Swim && heard == MoveMode.Air) Fx.Splash(new Vector3(transform.position.x, WorldShape.Surface(transform.position), transform.position.z), .8f);
                if (Mode is MoveMode.Hang or MoveMode.Climb) { Sfx.Play(g.rustle, transform.position, .55f, 26, .15f); if (Mode == MoveMode.Hang) Fx.Leaves(transform.position + Vector3.up * 1.2f, 5); }
                if (heard == MoveMode.Hang && Mode == MoveMode.Air) Sfx.Play(g.leap, transform.position, .4f, 24, .15f); if (heard == MoveMode.Air && Mode == MoveMode.Ground) Sfx.Play(g.land, transform.position, .35f, 18, .15f); heard = Mode;
            }
            if ((chatter -= Time.deltaTime) < 0) { chatter = Random.Range(18f, 55f); if (Mode != MoveMode.Downed) Sfx.Play(Random.Range(0, 6) switch { 0 => g.chirp1, 1 => g.chirp2, 2 => g.chirp3, 3 => g.ape1, 4 => g.ape2, _ => g.ape3 }, transform.position, .5f, 34, .18f); }
        }
        float drip, strokeAt; void Wet(float dt, GameConfig g)
        {
            var p = transform.position; if (p.y > WorldShape.WaterLevel + .2f || (drip -= dt) > 0) return; drip = .06f; if (WorldShape.Depth(p) < .02f || p.y > WorldShape.Surface(p) - .02f) return; float sp = new Vector2(Seen.x, Seen.z).magnitude; WaterRipples.Stamp(p + Seen * .05f, .20f, .008f + Mathf.Min(sp, 5) * .008f); if (Mode == MoveMode.Swim && sp > .6f && (strokeAt -= .06f) < 0) { strokeAt = .8f; Sfx.Play(g.stroke, p, .35f, 20, .15f); }
        }
        void Act(GameConfig g)
        {
            var p = transform.position + Vector3.up * .5f; switch (Emote) { case Emote.Laugh: Sfx.Play((state.Value.turn % 5) switch { 0 => g.laugh, 1 => g.hahaha1, 2 => g.hahaha2, 3 => g.laugh2, _ => g.hahaha3 }, p, .8f, 38, .14f); if (IsServer) Laughed?.Invoke(this); break; case Emote.Dance: Sfx.Play(g.chirp2, p, .5f, 28, .2f); break; case Emote.Wave: Sfx.Play(g.chirp1, p, .5f, 28, .15f); break; case Emote.Chest: Sfx.Play(g.chest, p, .8f, 42, .1f); break; case Emote.Flip: Sfx.Play(g.whoosh, p, .5f, 22, .1f); break; case Emote.Eat: Sfx.Play(g.munch, p, .45f, 16, .1f); break; case Emote.Poop: Sfx.Play(g.poop, p, .7f, 26, .12f); break; }
        }

        /// <summary>Called by the animator once the body is posed.</summary>
        public void Posed()
        {
            zip.Show(Mode == MoveMode.Zip, transform.position + Vector3.up * MonkeyMotor.Reach, transform); int k = Mode == MoveMode.Downed || !IsSpawned || Rifle || Bananas == 0 ? 0 : 1; bool full = Dung && IsSpawned && Mode != MoveMode.Downed, paw = Mode is MoveMode.Ground or MoveMode.Branch; if (full && !paw) k = 0;
            if (k != heldKind) { heldKind = k; if (held) Destroy(held); held = k == 0 ? null : Instantiate(GameConfig.Get.banana, transform); } if (held) held.transform.SetPositionAndRotation(TailTip.position - Vector3.up * .05f, transform.rotation * Quaternion.Euler(0, 90, 0));
            if (full != (bool)lump) { if (lump) Destroy(lump); lump = full ? Instantiate(GameConfig.Get.dung, transform) : null; if (lump) lump.transform.localScale *= 1.5f; if (full && !Worn) Fx.Stink(Palm.position); } if (full && lump) lump.transform.SetPositionAndRotation(paw ? Palm.position : TailTip.position, transform.rotation);          // hands are needed for climbing: the tail takes over
        }
    }
}
