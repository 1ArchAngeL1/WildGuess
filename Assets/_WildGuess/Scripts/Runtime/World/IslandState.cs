using System;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>What has changed on the island this round: opened furniture, picked banana plants, the radio, the gong. The server is in charge.</summary>
    public class IslandState : NetworkBehaviour
    {
        public static IslandState Instance { get; private set; } readonly NetworkVariable<ulong> opened = new(), bare = new(); readonly NetworkVariable<bool> radio = new(); readonly float[] regrow = new float[64], pried = new float[64]; float gongAt;
        public bool Radio => radio.Value; /// <summary>Server only: somebody rang the gong here.</summary>
        public static event Action<Vector3> Rang;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { Instance = null; Rang = null; }
        public override void OnNetworkSpawn() => Instance = this; public override void OnNetworkDespawn() { if (Instance == this) Instance = null; }
        public bool IsOpen(int id) => id >= 0 && (opened.Value >> id & 1) != 0; public bool HasBunch(int id) => (bare.Value >> id & 1) == 0;

        // ---- server side
        public void Begin() { opened.Value = 0; bare.Value = 0; Array.Clear(pried, 0, 64); }
        void Update() { if (!IsServer || bare.Value == 0) return; for (int i = 0; i < 64; i++) if ((bare.Value >> i & 1) != 0 && (regrow[i] -= Time.deltaTime) < 0) bare.Value &= ~(1ul << i); }
        public void Open(int id) => opened.Value |= 1ul << id;
        public bool Pick(int id, MonkeyAvatar who) { if (!HasBunch(id) || !who.TakeBananas(GameConfig.Get.bananasCarried)) return false; bare.Value |= 1ul << id; regrow[id] = GameConfig.Get.regrow; return true; }
        public void Gong() { if (Time.time < gongAt) return; gongAt = Time.time + 7; RungRpc(); Rang?.Invoke(global::WildGuess.Gong.Instance ? global::WildGuess.Gong.Instance.transform.position : default); }

        static bool Near(NetworkObjectReference who, Vector3 p, float reach, out NetworkObject o) => who.TryGet(out o) && Vector3.Distance(o.transform.position, p) < reach;
        /// <summary>Opens a piece of furniture. A nailed crate only gives way after enough prying.</summary>
        [Rpc(SendTo.Server)] public void OpenRpc(byte id, NetworkObjectReference who) { var s = Searchable.Get(id); if (s && !IsOpen(id) && Near(who, s.transform.position, 5, out _) && (s.pry <= 0 || pried[id] > s.pry - .7f)) Open(id); }
        /// <summary>Somebody is working on a nailed crate. Everybody near can hear it.</summary>
        [Rpc(SendTo.Server)] public void PryRpc(byte id, NetworkObjectReference who) { var s = Searchable.Get(id); if (!s || IsOpen(id) || !Near(who, s.transform.position, 5, out _)) return; pried[id] += Searchable.Bite; PriedRpc(id); Noise.Make(s.transform.position, 12); }
        [Rpc(SendTo.ClientsAndHost)] void PriedRpc(byte id) { var s = Searchable.Get(id); if (s) s.Creak(); }
        [Rpc(SendTo.Server)] public void PickRpc(byte id, NetworkObjectReference who) { var p = BananaPlant.Get(id); if (p && Near(who, p.transform.position, 5, out var o) && o.TryGetComponent<MonkeyAvatar>(out var m)) Pick(id, m); }
        [Rpc(SendTo.Server)] public void RadioRpc() => radio.Value = !radio.Value;
        [Rpc(SendTo.Server)] public void GongRpc() => Gong(); [Rpc(SendTo.ClientsAndHost)] void RungRpc() { if (global::WildGuess.Gong.Instance) global::WildGuess.Gong.Instance.Ring(); }
    }
}
