using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>What hit an animal: with which weapon, how many rounds went where, and from which side.</summary>
    public struct Blow : INetworkSerializeByMemcpy, IEquatable<Blow> { public byte kind, head, body, limb, tail, part; public Vector3 point, dir; public float far; public int Count => head + body + limb + tail; public bool Equals(Blow o) => point == o.point && dir == o.dir && Count == o.Count && kind == o.kind; }

    /// <summary>
    /// Anything a hunter can hit. Head and chest bring an animal down, an arm or a leg only wounds it, and a tail hardly matters.
    /// Only the server knows which monkeys are really players.
    /// </summary>
    public class Huntable : NetworkBehaviour
    {
        public string species = "monkey"; public Transform centre; public static readonly List<Huntable> All = new();
        readonly NetworkVariable<Blow> last = new(); readonly NetworkVariable<bool> wounded = new(), down = new(); public bool IsDown => down.Value; public Vector3 Centre => centre ? centre.position : transform.position + Vector3.up * .5f;
        /// <summary>Hit in an arm or a leg: slower for a while.</summary>
        public bool Wounded => wounded.Value && !down.Value; /// <summary>When and from where it was last hit, for the way it flinches.</summary>
        public float StruckAt { get; private set; } = -9; public Vector3 StruckDir { get; private set; } /// <summary>Metres per second, as seen on this machine.</summary>
        public Vector3 Moving => moving; /// <summary>The falling body, once it is down.</summary>
        public Ragdoll Body { get; private set; } /// <summary>Kilograms, and how far any part of it can be from the middle of the chest.</summary>
        public float Weight => species switch { "deer" => 55, "boar" => 60, "rabbit" => 2.5f, _ => 9 }; public float Reach => species switch { "deer" => 1.6f, "boar" => 1.3f, "rabbit" => .6f, _ => 1.25f };
        /// <summary>Server only: this one is a player (or a practice bot standing in for one).</summary>
        public bool Quarry { get; set; }
        public string QuarryName { get; set; }
        /// <summary>On the watched player's own machine: a telescope is on them.</summary>
        public event Action Watched; [Rpc(SendTo.Owner)] public void WatchedRpc() => Watched?.Invoke();
        /// <summary>On the followed player's own machine: a tracker has just read their chip.</summary>
        public event Action Tracked; [Rpc(SendTo.Owner)] public void TrackedRpc() => Tracked?.Invoke();
        /// <summary>What a telescope found out, kept on the hunters' machines until this time.</summary>
        public float MarkedUntil { get; private set; } public bool MarkedPlayer { get; private set; } public static readonly List<Huntable> Marked = new();
        public void Mark(bool player) { MarkedPlayer = player; MarkedUntil = Time.time + (player ? GameConfig.Get.studyMark : GameConfig.Get.wildMark); if (!Marked.Contains(this)) Marked.Add(this); }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { Marked.Clear(); All.Clear(); }

        Transform visual; Vector3 was, moving; float health = 100, healAt;
        void Awake() => visual = transform.Find("Visual");
        public override void OnNetworkSpawn() { All.Add(this); was = transform.position; down.OnValueChanged += OnDown; if (down.Value) Fall(Vector3.zero); }
        public override void OnNetworkDespawn() { All.Remove(this); down.OnValueChanged -= OnDown; Marked.Remove(this); HitMesh.Forget(this); if (Body && visual) Destroy(visual.gameObject); }

        void Update()
        {
            float dt = Time.deltaTime; if (dt > 0 && !down.Value) { var v = (transform.position - was) / dt; was = transform.position; if (v.sqrMagnitude < 900) moving = Vector3.Lerp(moving, v, 1 - Mathf.Exp(-14 * dt)); }
            if (IsServer && IsSpawned && health < 100 && Time.time > healAt && !down.Value) { health = Mathf.Min(100, health + dt * 6); if (wounded.Value && health > 78) wounded.Value = false; }
        }

        /// <summary>Server only. True when this brought it down.</summary>
        public bool Strike(in Blow b)
        {
            if (!IsServer || down.Value) return false; var d = GameConfig.Get.weapons[b.kind]; float near = d.melee ? 1 : Mathf.Lerp(1, d.farShare, Mathf.InverseLerp(d.range * .3f, d.range, b.far)); health -= d.damage * near * (b.head * 1.7f + b.body + b.limb * (d.melee || species == "rabbit" ? 1 : .5f) + b.tail * .12f); healAt = Time.time + 9;
            if (health <= .01f) { last.Value = b; TakeDown(); return true; } if (health < 78) wounded.Value = true; StruckRpc(b.dir); Noise.Make(b.point - b.dir * 2, 9); return false;
        }
        [Rpc(SendTo.ClientsAndHost)] void StruckRpc(Vector3 dir) { StruckAt = Time.time; StruckDir = dir; var c = GameConfig.Get; Sfx.Play(species == "monkey" ? UnityEngine.Random.value < .5f ? c.yowl1 : c.yowl2 : c.grunt, Centre, 1, 55, .1f); }

        void OnDown(bool a, bool b) { if (!b) return; Fx.Caught(Centre); var w = last.Value; var d = GameConfig.Get.weapons[w.kind]; Fall(w.dir * (d.knock * Mathf.Clamp(.55f + .45f * w.Count, 1, 2.6f))); }
        void Fall(Vector3 blow) { if (Body || !visual) return; Body = Ragdoll.Drop(this, visual, moving, blow, last.Value.part, last.Value.point); if (Body) visual.SetParent(null, true); }

        public void TakeDown() { if (!IsServer || down.Value) return; down.Value = true; Invoke(nameof(Vanish), Quarry ? 3.5f : 6); }
        void Vanish() { if (IsSpawned) { PuffRpc(); NetworkObject.Despawn(); } }
        [Rpc(SendTo.ClientsAndHost)] void PuffRpc() => Fx.Puff(Centre + Vector3.up * .1f);
    }
}
