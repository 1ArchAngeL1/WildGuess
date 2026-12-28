using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>What a missed throw leaves behind. A hunter who runs over it slips.</summary>
    public class Peel : NetworkBehaviour
    {
        static readonly List<Peel> all = new(); float life = 45; [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => all.Clear();
        public override void OnNetworkSpawn() { all.Add(this); foreach (var r in GetComponentsInChildren<Renderer>()) r.transform.localRotation *= Quaternion.Euler(0, NetworkObjectId * 77 % 360, 0); } public override void OnNetworkDespawn() => all.Remove(this);
        /// <summary>Server only.</summary>
        public static void Leave(Vector3 p, Vector3 n)
        {
            if (n.y < .6f && Physics.Raycast(p + n * .2f, Vector3.down, out var h, 30, Layers.World)) { p = h.point; n = h.normal; } if (p.y < WorldShape.WaterLevel) return; if (all.Count >= 14) all[0].NetworkObject.Despawn(); if (MatchManager.Instance) MatchManager.Instance.SpawnPeel(p + n * .01f, Quaternion.FromToRotation(Vector3.up, n));
        }
        void Update()
        {
            if (!IsServer || !IsSpawned) return; if ((life -= Time.deltaTime) < 0) { NetworkObject.Despawn(); return; }
            foreach (var h in HunterAvatar.All) { if (!h) continue; var d = h.transform.position - transform.position; if (Mathf.Abs(d.y) < .5f && d.x * d.x + d.z * d.z < .16f && new Vector2(h.Velocity.x, h.Velocity.z).magnitude > 2.4f) { h.Slip(); NetworkObject.Despawn(); return; } }
        }
    }
}
