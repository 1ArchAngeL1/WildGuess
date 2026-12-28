using System.Collections.Generic;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    public enum Role : byte { None, Hunter, Monkey }

    /// <summary>One connected person: name, role and result. Their body is a separate object, spawned each round.</summary>
    public class PlayerSession : NetworkBehaviour
    {
        public static readonly List<PlayerSession> All = new(); public static PlayerSession Local { get; private set; }
        readonly NetworkVariable<FixedString32Bytes> title = new(); readonly NetworkVariable<Role> role = new(); readonly NetworkVariable<bool> alive = new();
        public string Title => title.Value.ToString(); public Role Role { get => role.Value; set => role.Value = value; } public bool Alive { get => alive.Value; set => alive.Value = value; } public int TimesHunter { get; set; }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() { All.Clear(); Local = null; }
        public override void OnNetworkSpawn() { if (IsServer) { int least = int.MaxValue; foreach (var p in All) if (p) least = Mathf.Min(least, p.TimesHunter); TimesHunter = least == int.MaxValue ? 0 : least; } All.Add(this);        // newcomers queue for the hunter role like everyone else
            if (IsOwner) { Local = this; NameRpc(PlayerPrefs.GetString("wg.name", "Player")); } }
        public override void OnNetworkDespawn() { All.Remove(this); if (Local == this) Local = null; }
        [Rpc(SendTo.Server)] void NameRpc(FixedString32Bytes n) => title.Value = Unique(n.ToString().Trim());

        // two people with the same name would be impossible to tell apart in the lobby and in "… was caught!"
        string Unique(string n) { if (n == "") n = "Player"; if (n.Length > 20) n = n[..20]; string t = n; for (int i = 2; All.Exists(p => p && p != this && p.Title == t); i++) t = n + " " + i; return t; }
    }
}
