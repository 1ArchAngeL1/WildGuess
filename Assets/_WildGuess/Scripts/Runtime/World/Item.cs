using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.AI;
using Random = UnityEngine.Random;

namespace WildGuess
{
    public enum ItemKind : byte { Bananas, Coffee, Peanuts, Rounds, MonkeyTracker, RifleTracker, Rifle }

    /// <summary>
    /// Something to grab: bananas for monkeys, coffee, peanuts, rounds and trackers for hunters, and the drum rifle, which both sides want.
    /// It lies in the open or inside furniture. The rifle can also hang from the tail of a monkey, fly through the air, or drift in the sea.
    /// </summary>
    [DefaultExecutionOrder(70)]
    public class Item : NetworkBehaviour, IInteractable, IMonkeyUse
    {
        const float Fall = 11, Settle = .32f;
        /// <summary>Where it is and how it got there. One value, so every machine flies the same arc.</summary>
        struct Spot : INetworkSerializeByMemcpy, IEquatable<Spot> { public Vector3 from, speed, to; public double start; public float fly; public ulong carrier; public bool sunk; public bool Equals(Spot o) => from == o.from && to == o.to && start == o.start && carrier == o.carrier && sunk == o.sunk; }
        public static readonly List<Item> All = new(); readonly NetworkVariable<byte> kind = new(); readonly NetworkVariable<sbyte> box = new(-1); readonly NetworkVariable<Spot> spot = new(); GameObject shown; float glint, turn, ashore; double landed; int clip = -1, reserve = -1;
        /// <summary>Set by the server before spawning.</summary>
        public ItemKind Kind0 { get; set; } public int Box0 { get; set; } = -1; public int Clip0 { get; set; } = -1; public int Reserve0 { get; set; } = -1;
        public ItemKind Kind => (ItemKind)kind.Value; public int Box => box.Value; public bool Carried => spot.Value.carrier != 0; public bool Sunk => spot.Value.sunk; float Age => (float)(NetworkManager.ServerTime.Time - spot.Value.start); bool Flying => spot.Value.fly > 0 && Age < spot.Value.fly + Settle;
        /// <summary>Lying where somebody can take it.</summary>
        public bool Free => !Carried && !Sunk && !Flying && (box.Value < 0 || IslandState.Instance && IslandState.Instance.IsOpen(box.Value));
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => All.Clear();
        public MonkeyAvatar Carrier => Carried && NetworkManager && NetworkManager.SpawnManager.SpawnedObjects.TryGetValue(spot.Value.carrier, out var o) ? o.GetComponent<MonkeyAvatar>() : null;
        public static Item CarriedBy(MonkeyAvatar m) { foreach (var i in All) if (i && i.Carried && i.spot.Value.carrier == m.NetworkObjectId) return i; return null; }
        /// <summary>The drum rifle while no hunter has it.</summary>
        public static Item Rifle { get { foreach (var i in All) if (i && i.IsSpawned && i.Kind == ItemKind.Rifle) return i; return null; } }

        public override void OnNetworkSpawn()
        {
            All.Add(this); if (IsServer) { kind.Value = (byte)Kind0; box.Value = (sbyte)Box0; spot.Value = new Spot { to = transform.position }; clip = Clip0; reserve = Reserve0; } var c = GameConfig.Get;
            shown = Instantiate(Kind switch { ItemKind.Bananas => c.bananaHand, ItemKind.Coffee => c.thermos, ItemKind.Peanuts => c.peanuts, ItemKind.Rounds => c.rounds, ItemKind.MonkeyTracker => c.monkeyTracker, ItemKind.RifleTracker => c.rifleTracker, _ => c.weapons[WeaponDef.Drum].model }, transform);
            foreach (var x in shown.GetComponentsInChildren<Collider>()) Destroy(x); turn = Random.value * 360; if (Kind == ItemKind.Rifle) { shown.transform.SetLocalPositionAndRotation(new Vector3(-.12f, .04f, 0), Quaternion.Euler(0, 90, 0) * Quaternion.Euler(0, 0, 90)); GetComponent<SphereCollider>().radius = .42f; } else if (Kind is ItemKind.MonkeyTracker or ItemKind.RifleTracker) shown.transform.SetLocalPositionAndRotation(new Vector3(0, .05f, 0), Quaternion.Euler(90, 0, 0)); Place();
        }
        public override void OnNetworkDespawn() => All.Remove(this);

        // ---- who may take what
        public string Prompt
        {
            get { var h = HunterAvatar.Local; return !IsSpawned || !Free || !h ? null : Kind switch { ItemKind.Coffee => "Drink the coffee", ItemKind.Peanuts => "Take the peanuts", ItemKind.Rounds => h.Arsenal.Def != null ? "Take ammunition" : null, ItemKind.MonkeyTracker => h.Charge(Gadget.Monkey) > .95f ? null : h.Has(Gadget.Monkey) ? "Take fresh batteries" : "Take the monkey tracker", ItemKind.RifleTracker => h.Has(Gadget.Rifle) ? null : "Take the rifle tracker", ItemKind.Rifle => h.Arsenal.Full ? "Swap for the drum rifle" : "Take the drum rifle", _ => null }; }
        }
        public void Interact(HunterAvatar who) => TakeRpc(who.NetworkObject);
        public string PromptFor(MonkeyAvatar who) => !IsSpawned || !Free ? null : Kind switch { ItemKind.Rifle => CarriedBy(who) ? null : "Take the drum rifle away", ItemKind.Bananas => who.Bananas < GameConfig.Get.bananasCarried ? "Take the bananas" : null, _ => null }; public void Use(MonkeyAvatar who) => TakeRpc(who.NetworkObject);
        [Rpc(SendTo.Server)] void TakeRpc(NetworkObjectReference r) { if (r.TryGet(out var o)) Take(o); }
        /// <summary>Server only.</summary>
        public void Take(NetworkObject o)
        {
            if (!IsSpawned || !Free || Vector3.Distance(o.transform.position, transform.position) > 4.5f) return; var mm = MatchManager.Instance;
            if (o.TryGetComponent<MonkeyAvatar>(out var m))
            {
                if (m.Hunt.IsDown) return; if (Kind == ItemKind.Rifle) { if (CarriedBy(m)) return; box.Value = -1; spot.Value = new Spot { carrier = m.NetworkObjectId, to = transform.position }; TakenRpc(); if (mm) mm.Tell("A monkey is carrying the drum rifle away!", false); return; }
                if (Kind != ItemKind.Bananas || !m.TakeBananas(GameConfig.Get.bananasCarried)) return;
            }
            else if (o.TryGetComponent<HunterAvatar>(out var h)) switch (Kind)
            {
                case ItemKind.Coffee: h.Coffee(); break; case ItemKind.Peanuts: if (!h.TakePeanuts()) return; break; case ItemKind.Rounds: if (!h.Arsenal.GiveAmmo()) return; break;
                case ItemKind.MonkeyTracker: h.Equip(Gadget.Monkey); break; case ItemKind.RifleTracker: h.Equip(Gadget.Rifle); break;
                case ItemKind.Rifle: var old = h.Arsenal.Give(WeaponDef.Drum, clip, reserve); if (mm) { mm.PutDown(old, transform.position); mm.Tell("A hunter has found the drum rifle!", true); } break; default: return;
            }
            else return; TakenRpc(); NetworkObject.Despawn();
        }
        [Rpc(SendTo.ClientsAndHost)] void TakenRpc() { var c = GameConfig.Get; Sfx.Play(Kind switch { ItemKind.Coffee => c.slurp, ItemKind.Rifle => c.draw, ItemKind.Rounds => c.casings, _ => c.pickup }, transform.position, .8f, 22); }

        // ---- the drum rifle on the move (server)
        /// <summary>Lets go of it with this speed. Works out at once where it will end up.</summary>
        public void Fling(Vector3 from, Vector3 v)
        {
            var s = new Spot { from = from, speed = v, start = NetworkManager.ServerTime.Time }; var p = from; const float step = .03f; bool wall = false; while (s.fly < 6)
            {
                var q = At(s, s.fly + step); var d = q - p; if (Physics.Raycast(p, d.normalized, out var h, d.magnitude, Layers.World)) { p = h.point + h.normal * .12f; wall = h.normal.y < .55f; s.fly += step; break; } p = q; s.fly += step; if (p.y < WorldShape.WaterLevel - .1f && WorldShape.Depth(p) > .35f) break;
            }
            s.to = p; if (wall && Physics.Raycast(p, Vector3.down, out var g, 40, Layers.World)) s.to = g.point; if (WorldShape.Depth(s.to) > .55f && s.to.y < WorldShape.WaterLevel + .1f) { s.sunk = true; s.to = p; ashore = s.fly + GameConfig.Get.washAshore; }
            else if (!NavMesh.SamplePosition(s.to, out _, 1.3f, NavMesh.AllAreas) && NavMesh.SamplePosition(s.to, out var near, 14, NavMesh.AllAreas)) s.to = near.position;        // never out of everybody's reach
            spot.Value = s; if (s.sunk && MatchManager.Instance) MatchManager.Instance.Tell("The drum rifle went into the sea. The tide will wash it ashore somewhere.", false);
        }
        static Vector3 At(in Spot s, float t) => s.from + s.speed * t + Vector3.down * (.5f * Fall * t * t);
        [Rpc(SendTo.Server)] public void ThrowRpc(Vector3 v) { var m = Carrier; if (!m || m.Hunt.IsDown) return; float max = GameConfig.Get.rifleThrow * 1.6f; if (v.magnitude > max) v = v.normalized * max; Fling(m.transform.position + Vector3.up * .85f + new Vector3(v.x, 0, v.z).normalized * .3f, v); }

        void LateUpdate()
        {
            if (!IsSpawned) return; Place(); if (IsServer) Watch(); if (Kind != ItemKind.Rifle) return; if (Free && (glint -= Time.deltaTime) < 0) { glint = Random.Range(.9f, 1.8f); Fx.Spark(transform.position, 1); }
            var s = spot.Value; if (s.fly > 0 && landed != s.start && Age >= s.fly) { landed = s.start; if (Age < s.fly + 1) { if (s.sunk) { Fx.Splash(s.to, 1.4f); } else { Sfx.Play(GameConfig.Get.clatter, s.to, .9f, 45); Fx.Thump(s.to); } } if (IsServer) Noise.Make(s.to, 14); }
        }
        void Place()
        {
            var o = spot.Value; bool see = !(o.sunk && Age > o.fly + .15f); if (shown.activeSelf != see) shown.SetActive(see); var m = Carrier; if (m) { if (m.TailTip) transform.SetPositionAndRotation(m.TailTip.position - Vector3.up * .04f, m.transform.rotation * Quaternion.Euler(0, 0, 10 * Mathf.Sin(Time.time * 5))); return; }
            var s = Searchable.Get(box.Value); if (s) { transform.SetPositionAndRotation(s.anchor.position, s.anchor.rotation); return; } float a = o.fly > 0 ? Age : 99; Vector3 p = a < o.fly ? At(o, a) : a < o.fly + Settle ? Vector3.Lerp(At(o, o.fly), o.to, Mathf.Pow((a - o.fly) / Settle, 2)) : o.to; transform.SetPositionAndRotation(p, Quaternion.Euler(0, turn + Mathf.Min(a, o.fly) * 500, 0));
        }
        void Watch()
        {
            if (Carried) { var m = Carrier; if (!m || m.Hunt.IsDown) Fling(m ? m.transform.position + Vector3.up * .6f : transform.position, Vector3.up * 1.5f); return; }
            if (Sunk && Age > ashore) { for (int i = 0; i < 40; i++) { float a = Random.value * 6.2832f, r = 155; var d = new Vector2(Mathf.Cos(a), Mathf.Sin(a)); while (r > 60 && WorldShape.Coast(d * r) > -1.2f) r -= .2f; var g = WorldShape.Ground(d.x * r, d.y * r); if (Vector3.Distance(g, spot.Value.to) < 30 || !NavMesh.SamplePosition(g, out var h, 1.5f, NavMesh.AllAreas)) continue; spot.Value = new Spot { to = h.position }; if (MatchManager.Instance) MatchManager.Instance.Tell("The tide has washed the drum rifle ashore.", true); return; } }
        }
    }
}
