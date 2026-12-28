using System;
using System.Collections.Generic;
using System.Linq;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.AI;
using Random = UnityEngine.Random;

namespace WildGuess
{
    public enum Phase : byte { Lobby, Hiding, Hunt, Results }
    public enum Practice { None, AsHunter, AsMonkey }

    /// <summary>Runs the round: picks hunters, fills the forest, keeps time and decides who won. The server is in charge.</summary>
    public class MatchManager : NetworkBehaviour
    {
        public static MatchManager Instance { get; private set; } public static Practice Practice; /// <summary>Set before hosting: strangers are sent here by the servers, and rounds start by themselves.</summary>
        public static bool Public;
        readonly NetworkVariable<Phase> phase = new(); readonly NetworkVariable<double> endsAt = new(); readonly NetworkVariable<byte> left = new(), total = new(); readonly NetworkVariable<bool> huntersWon = new(); readonly NetworkVariable<ushort> shots = new(), wasted = new(); readonly NetworkVariable<bool> open = new(), warmup = new(); readonly NetworkVariable<MatchRules> rules = new();
        public Phase Phase => phase.Value; public float TimeLeft => IsSpawned ? Mathf.Max(0, (float)(endsAt.Value - NetworkManager.ServerTime.Time)) : 0; public int MonkeysLeft => left.Value; public int MonkeysTotal => total.Value; /// <summary>How many more the hunters must catch to win.</summary>
        public int StillNeeded => Mathf.Max(0, GameConfig.Get.CatchGoal(total.Value) - (total.Value - left.Value)); public bool HuntersWon => huntersWon.Value; public int Shots => shots.Value; public int Wasted => wasted.Value; public bool IsPublic => open.Value; /// <summary>Set by the host between rounds.</summary>
        public MatchRules Rules { get => rules.Value; set { if (!IsServer || Phase != Phase.Lobby || open.Value) return; rules.Value = value; MatchRules.Saved = value; } } /// <summary>A lone player passing the time against a bot until somebody joins.</summary>
        public bool Warmup => warmup.Value; /// <summary>New players can still be sent here: no hunt is on, or only a warm-up.</summary>
        public bool Joinable => warmup.Value || Phase != Phase.Hunt && !(Phase == Phase.Hiding && TimeLeft < 7); public bool HunterFree => phase.Value == Phase.Hunt || phase.Value == Phase.Results;
        public event Action<string, bool> Feed; public event Action<Phase> PhaseChanged; readonly List<NetworkObject> spawned = new(); class Quarry { public Huntable body; public PlayerSession who; public bool caught; public float called; } readonly List<Quarry> quarry = new(); GameConfig cfg; Coroutine filling; float dryCheck, callWait, length; int gathered; /// <summary>Server only: a hidden player gave themselves away here.</summary>
        public static event Action<Vector3> Called;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { Instance = null; Practice = Practice.None; Public = false; Called = null; }

        public override void OnNetworkSpawn() { Instance = this; cfg = GameConfig.Get; phase.OnValueChanged += Moved; if (IsServer) { open.Value = Public; rules.Value = Public ? MatchRules.Standard : MatchRules.Saved; NetworkManager.OnClientDisconnectCallback += Left; if (Practice != Practice.None) Invoke(nameof(StartRound), .2f); } PhaseChanged?.Invoke(Phase); }
        public override void OnNetworkDespawn() { phase.OnValueChanged -= Moved; if (IsServer && NetworkManager) NetworkManager.OnClientDisconnectCallback -= Left; if (Instance == this) Instance = null; }
        void Moved(Phase a, Phase b) => PhaseChanged?.Invoke(b);
        void Left(ulong id) { if (Phase is Phase.Hiding or Phase.Hunt) Invoke(nameof(Count), .3f); }

        /// <summary>How many of the people here will hunt, and how many bots join each side.</summary>
        public static (int people, int hunterBots, int monkeyBots) Sides(int people, in MatchRules r)
        {
            if (Practice != Practice.None) { int bots = Practice == Practice.AsHunter ? Mathf.Max(1, r.bots) : r.bots, h = r.Hunters(1 + bots); return Practice == Practice.AsHunter ? (1, h - 1, bots) : (0, h, bots); }
            int fill = Public ? 0 : r.fill, want = r.Hunters(people + fill), able = Mathf.Max(0, people - 1); int hunt = Mathf.Min(want, able); return (hunt, hunt == 0 ? want : 0, fill);
        }

        // ------------------------------------------------------------ round start
        public void StartRound()
        {
            if (!IsServer || Phase is Phase.Hiding or Phase.Hunt) return; Clear(); var people = PlayerSession.All.Where(p => p).ToList(); if (people.Count == 0) return; warmup.Value = open.Value && people.Count == 1; var r = rules.Value; var (hunting, hunterBots, monkeyBots) = Sides(people.Count, r); var chosen = new HashSet<PlayerSession>();
            if (Practice == Practice.AsHunter) chosen.Add(people[0]); else foreach (var p in people.OrderBy(p => p.TimesHunter).ThenBy(_ => Random.value).Take(hunting)) { p.TimesHunter++; chosen.Add(p); }       // everyone gets a turn
            shots.Value = 0; wasted.Value = 0; var hs = Points(SpawnKind.Hunter); var ms = Points(SpawnKind.Monkey); var lab = Points(SpawnKind.Lab); int h = 0, m = 0;
            foreach (var p in people)
            {
                bool hunt = chosen.Contains(p); p.Role = hunt ? Role.Hunter : Role.Monkey; p.Alive = true; if (hunt) { SpawnHunter(hs[h % hs.Count], p.OwnerClientId, true, h / hs.Count); h++; } else quarry.Add(new Quarry { body = SpawnMonkey(Spot(lab, m++, .5f), p.OwnerClientId, true, p.Title, false), who = p });
            }
            for (int i = 0; i < hunterBots; i++, h++) SpawnHunter(hs[h % hs.Count], NetworkManager.ServerClientId, false, h / hs.Count);
            var numbers = Enumerable.Range(1, 40).OrderBy(_ => Random.value).ToArray(); for (int i = 0; i < monkeyBots; i++) quarry.Add(new Quarry { body = SpawnMonkey(Spot(lab, m++, .5f), NetworkManager.ServerClientId, true, $"Subject {numbers[i]:00}", true) });
            filling = StartCoroutine(Fill(cfg.WildMonkeys(quarry.Count, r), ms));
            var ws = Points(SpawnKind.Weapon); int guns = Mathf.Min(cfg.weaponSpawns.Length, ws.Count, 1 + h), boxes = cfg.AmmoBoxes(quarry.Count, r); for (int i = 0; i < guns; i++) SpawnLoot(cfg.weaponPickup, ws[i], cfg.weaponSpawns[i]); var am = Points(SpawnKind.Ammo); for (int i = 0; i < boxes && i < am.Count; i++) SpawnLoot(cfg.ammoPickup, am[i], 0);
            var high = Points(SpawnKind.High); if (high.Count > 0) SpawnLoot(cfg.weaponPickup, high[0], WeaponDef.Sniper); IslandState.Instance.Begin(); Things(r, h); foreach (var q in quarry) if (q.body && q.body.TryGetComponent<MonkeyAvatar>(out var a)) a.TakeBananas(1);
            total.Value = (byte)quarry.Count; left.Value = total.Value; Go(Phase.Hiding, r.HeadStart);
        }

        /// <summary>Fills the furniture, the tables and the nailed crates. Where things are is different every round.</summary>
        void Things(in MatchRules r, int hunters)
        {
            var boxes = Searchable.All.Where(s => s.pry <= 0).OrderBy(_ => Random.value).ToList(); var crates = Searchable.All.Where(s => s.pry > 0).OrderBy(_ => Random.value).ToList(); var tables = Points(SpawnKind.Item); int b = 0, c = 0, t = 0;
            if (r.rifle > 0 && crates.Count > 0) Put(ItemKind.Rifle, default, crates[c++].id); if (r.trackers > 0) { for (int i = 0; i < Mathf.Clamp(hunters, 2, 3); i++) if (i % 2 == 0 && b < boxes.Count) Put(ItemKind.MonkeyTracker, default, boxes[b++].id); else if (t < tables.Count) Put(ItemKind.MonkeyTracker, tables[t++].position, -1); if (r.rifle > 0) { if (Random.value < .5f && t < tables.Count) Put(ItemKind.RifleTracker, tables[t++].position, -1); else if (b < boxes.Count) Put(ItemKind.RifleTracker, default, boxes[b++].id); } }
            ItemKind[] rest = { ItemKind.Rounds, ItemKind.Coffee, ItemKind.Bananas, ItemKind.Peanuts, ItemKind.Rounds, ItemKind.Bananas, ItemKind.Peanuts, ItemKind.Coffee }; for (int i = 0; b < boxes.Count; b++) if (Random.value < .85f) Put(rest[i++ % rest.Length], default, boxes[b].id); for (int i = 0; t < tables.Count && i < 5; t++, i++) Put(rest[(i + 1) % rest.Length], tables[t].position, -1);
            for (; c < crates.Count; c++) if (Random.value < .6f) Put(c % 3 == 2 ? ItemKind.Coffee : ItemKind.Rounds, default, crates[c].id);
            var ball = Points(SpawnKind.Ball); if (ball.Count > 0) Spawn<BeachBall>(cfg.ball, ball[0].position + Vector3.up * .5f, 0, NetworkManager.ServerClientId, null);
        }
        Item Put(ItemKind kind, Vector3 p, int box, int clip = -1, int reserve = -1) { if (box >= 0) p = Searchable.Get(box).anchor.position; return Spawn<Item>(cfg.item, p, 0, NetworkManager.ServerClientId, i => { i.Kind0 = kind; i.Box0 = box; i.Clip0 = clip; i.Reserve0 = reserve; }); }
        public void SpawnPeel(Vector3 p, Quaternion q) => Spawn<Peel>(cfg.peel, p, 0, NetworkManager.ServerClientId, x => x.transform.rotation = q);
        /// <summary>Leaves a gun somebody has swapped on the ground, with the rounds still in it.</summary>
        public void PutDown(HunterArsenal.Slot gun, Vector3 p) { if (gun.Empty) return; if (Physics.Raycast(p + Vector3.up * .4f, Vector3.down, out var h, 6, Layers.World)) p = h.point; if (gun.kind == WeaponDef.Drum) Put(ItemKind.Rifle, p, -1, gun.clip, gun.reserve); else Spawn<Loot>(cfg.weaponPickup, p, Random.value * 360, NetworkManager.ServerClientId, l => { l.Kind = gun.kind; l.Hold(gun.clip, gun.reserve); }); }

        static List<Transform> Points(SpawnKind k) => FindObjectsByType<SpawnPoint>(FindObjectsSortMode.InstanceID).Where(p => p.kind == k).OrderBy(_ => Random.value).Select(p => p.transform).ToList();
        static Vector3 Spot(List<Transform> ms, int i, float spread) { var p = ms[i % ms.Count].position; var r = Random.insideUnitCircle * spread; p += new Vector3(r.x, 0, r.y); if (NavMesh.SamplePosition(p, out var hit, 5, NavMesh.AllAreas)) p = hit.position; return p + Vector3.up * .06f; }
        T Spawn<T>(GameObject prefab, Vector3 p, float yaw, ulong owner, Action<T> setup) where T : Component { var g = Instantiate(prefab, p, Quaternion.Euler(0, yaw, 0)); var c = g.GetComponent<T>(); setup?.Invoke(c); var no = g.GetComponent<NetworkObject>(); no.SpawnWithOwnership(owner, true); spawned.Add(no); return c; }
        void SpawnHunter(Transform at, ulong owner, bool person, int row) => Spawn<HunterAvatar>(cfg.hunter, at.position + at.forward * (row * 1.4f) + Vector3.up * .05f, at.eulerAngles.y, owner, a => { a.Piloted = person; a.LookSeed = Random.Range(0, 100000); });
        Huntable SpawnMonkey(Vector3 p, ulong owner, bool isQuarry, string who, bool brain) => Spawn<MonkeyAvatar>(cfg.monkey, p, Random.value * 360, owner, a => { a.Piloted = !brain; a.LookSeed = Random.Range(0, 100000); var h = a.GetComponent<Huntable>(); h.Quarry = isQuarry; h.QuarryName = who; if (brain) a.GetComponent<MonkeyBrain>().wary = isQuarry; }).GetComponent<Huntable>();
        /// <summary>One animal a frame: all of them at once would freeze everybody's game for a moment.</summary>
        System.Collections.IEnumerator Fill(int wild, List<Transform> ms)
        {
            for (int i = 0; i < wild; i++) { yield return null; var a = SpawnMonkey(Spot(ms, i, 3), NetworkManager.ServerClientId, false, null, true).GetComponent<MonkeyAvatar>(); if (Random.value < .45f) a.TakeBananas(Random.Range(1, 3)); }
            foreach (var (prefab, n) in new[] { (cfg.deerPrefab, cfg.deer), (cfg.boarPrefab, cfg.boars), (cfg.rabbitPrefab, cfg.rabbits) }) for (int i = 0; i < n; i++) { yield return null; Animal(prefab); }
        }
        void Animal(GameObject prefab) { var r = Random.insideUnitCircle * 98; if (WorldShape.Coast(r) < -4 && NavMesh.SamplePosition(WorldShape.Ground(r.x, r.y), out var hit, 6, NavMesh.AllAreas)) Spawn<Huntable>(prefab, hit.position, Random.value * 360, NetworkManager.ServerClientId, null); }
        void SpawnLoot(GameObject prefab, Transform at, int kind) => Spawn<Loot>(prefab, at.position, at.eulerAngles.y, NetworkManager.ServerClientId, l => l.Kind = kind);
        void Clear() { if (filling != null) StopCoroutine(filling); foreach (var o in spawned) if (o && o.IsSpawned) o.Despawn(); spawned.RemoveAll(o => !o); foreach (var o in spawned) if (o) Destroy(o.gameObject); spawned.Clear(); quarry.Clear(); }
        void Go(Phase p, float seconds) { endsAt.Value = NetworkManager.ServerTime.Time + seconds; phase.Value = p; }

        // ------------------------------------------------------------ during the round
        void Update()
        {
            if (!IsServer || !IsSpawned) return; int here = 0; foreach (var p in PlayerSession.All) if (p && p.Title != "") here++;
            if (Phase == Phase.Lobby) { if (open.Value) Gather(here); return; }
            if (warmup.Value && here > 1) { FeedRpc("Somebody joined. Getting a real hunt ready.", true); ToLobby(); return; }
            if (Phase == Phase.Hiding && TimeLeft > 5) foreach (var p in PlayerSession.All) if (p && p.Title != "" && p.Role == Role.None) Late(p);
            if (TimeLeft <= 0) switch (Phase) { case Phase.Hiding: length = cfg.HuntSeconds(total.Value, HunterAvatar.All.Count, rules.Value); callWait = 0; Go(Phase.Hunt, length); break; case Phase.Hunt: Finish(false); break; case Phase.Results: ToLobby(); if (Practice != Practice.None) StartRound(); break; }
            if (Phase == Phase.Hunt && TimeLeft < length * cfg.callFrom && (callWait -= Time.deltaTime) < 0) { callWait = cfg.CallEvery(HunterAvatar.All.Count); CallOut(); }
            if (Phase == Phase.Hunt && (dryCheck -= Time.deltaTime) < 0) { dryCheck = 1.5f; if (HunterAvatar.All.Count == 0) { FeedRpc("The last hunter left", false); Finish(false); } }
        }

        /// <summary>Whoever has been quiet the longest makes a noise the hunters can follow.</summary>
        void CallOut() { Quarry pick = null; foreach (var q in quarry) if (!q.caught && q.body && (pick == null || q.called < pick.called)) pick = q; if (pick == null) return; pick.called = Time.time; Called?.Invoke(pick.body.transform.position); CallRpc(pick.body.NetworkObject); }
        [Rpc(SendTo.ClientsAndHost)] void CallRpc(NetworkObjectReference who)
        {
            if (!who.TryGet(out var o)) return; var c = GameConfig.Get; Sfx.Play(c.chirp1, o.transform.position, 1, 95, 0); Sfx.Play(c.chirp3, o.transform.position, 1, 95, 0); bool me = MonkeyAvatar.Local && MonkeyAvatar.Local.gameObject == o.gameObject; Feed?.Invoke(me ? "You called out. The hunters heard you." : HunterAvatar.Local ? "A hidden player called out. Follow the sound." : "A hidden player called out.", !me);
        }

        /// <summary>Server only: tells everybody something.</summary>
        public void Tell(string text, bool goodForHunters) { if (IsSpawned) FeedRpc(text, goodForHunters); }
        /// <summary>Server only: a banana found a hunter's face.</summary>
        public void HunterHit(MonkeyAvatar by, Mess what) { if (Phase == Phase.Hunt) FeedRpc(what == Mess.Dung ? "A monkey hit a hunter with its own poop." : "Somebody hit a hunter with a banana.", false); }
        /// <summary>Server only: the players and stand-ins who are still free.</summary>
        public IEnumerable<Huntable> Hidden { get { foreach (var q in quarry) if (!q.caught && q.body && !q.body.IsDown) yield return q.body; } }

        void ToLobby() { Clear(); foreach (var p in PlayerSession.All) p.Role = Role.None; warmup.Value = false; gathered = 0; phase.Value = Phase.Lobby; }
        /// <summary>A public game has nobody to press start. It counts down as soon as two people are in; a lone player warms up against a bot.</summary>
        void Gather(int n)
        {
            if (n == 0) { gathered = 0; return; } if (n != gathered) { float wait = n == 1 ? cfg.warmupWait : n >= cfg.maxPlayers ? 4 : gathered < 2 ? cfg.publicWait : Mathf.Max(TimeLeft, 5); gathered = n; endsAt.Value = NetworkManager.ServerTime.Time + wait; } else if (TimeLeft <= 0) StartRound();
        }
        /// <summary>Somebody who arrives while the others are still hiding plays this round too.</summary>
        void Late(PlayerSession p) { p.Role = Role.Monkey; p.Alive = true; quarry.Add(new Quarry { body = SpawnMonkey(Spot(Points(SpawnKind.Lab), 0, .5f), p.OwnerClientId, true, p.Title, false), who = p }); if (quarry[^1].body.TryGetComponent<MonkeyAvatar>(out var a)) a.TakeBananas(1); Count(); }

        public void ShotFired() => shots.Value++;
        /// <summary>Server only: a hunter has brought something down.</summary>
        public void Fell(HunterArsenal by, Huntable hit, bool wasQuarry)
        {
            if (wasQuarry) { foreach (var q in quarry) if (q.body == hit) { q.caught = true; if (q.who) q.who.Alive = false; if (q.who && Practice == Practice.AsMonkey) { FeedRpc("You were caught.", true); left.Value--; Finish(true); return; } } FeedRpc($"{hit.QuarryName} was caught!", true); Count(); } else { wasted.Value++; if (Phase == Phase.Hunt) endsAt.Value -= cfg.wildPenalty; FeedRpc($"That was only a wild {hit.species}. {cfg.wildPenalty:0} seconds lost.", false); }
        }
        void Count() { if (!IsServer) return; quarry.RemoveAll(q => !q.body && !q.caught); total.Value = (byte)quarry.Count; int n = quarry.Count(q => !q.caught); left.Value = (byte)n;       // somebody who leaves is not caught, just gone
            if ((Phase is Phase.Hunt or Phase.Hiding) && (n == 0 || StillNeeded == 0)) Finish(true); }
        void Finish(bool hunters) { if (Phase is Phase.Results or Phase.Lobby) return; huntersWon.Value = hunters; Go(Phase.Results, cfg.resultSeconds); }
        [Rpc(SendTo.ClientsAndHost)] void FeedRpc(FixedString128Bytes text, bool good) => Feed?.Invoke(text.ToString(), good);
    }
}
