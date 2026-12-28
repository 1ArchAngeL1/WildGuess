using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;

namespace WildGuess
{
    /// <summary>A weapon or ammunition box waiting to be found.</summary>
    public class Loot : NetworkBehaviour, IInteractable
    {
        public bool ammo; public Transform display; public static readonly List<Loot> All = new(); readonly NetworkVariable<sbyte> kind = new(); public int Kind { get; set; }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ClearStatics() => All.Clear();
        public string Prompt
        {
            get { if (ammo) return "Take ammunition"; var h = HunterAvatar.Local; string t = GameConfig.Get.weapons[kind.Value].title; return h && h.Arsenal.Has(kind.Value) ? "Take ammunition from the " + t.ToLower() : h && h.Arsenal.Full ? "Swap for the " + t.ToLower() : "Take the " + t.ToLower(); }
        }
        /// <summary>Server only: shots this would give a hunter.</summary>
        public int Rounds { get { if (ammo) return 1; var d = GameConfig.Get.weapons[kind.Value]; return clip < 0 ? d.clip + d.reserve : clip + reserve; } }
        int clip = -1, reserve = -1;       // rounds left in a weapon somebody put down
        /// <summary>Server only, before spawning.</summary>
        public void Hold(int c, int r) { clip = c; reserve = r; }

        public override void OnNetworkSpawn() { All.Add(this); if (IsServer) kind.Value = (sbyte)Kind; Show(0, kind.Value); kind.OnValueChanged += Show; }
        public override void OnNetworkDespawn() { All.Remove(this); kind.OnValueChanged -= Show; }
        void Show(sbyte a, sbyte b) { if (ammo) return; foreach (Transform t in display) Destroy(t.gameObject); var g = Instantiate(GameConfig.Get.weapons[b].model, display); g.transform.localPosition = new Vector3(0, .04f, 0); g.transform.localRotation = Quaternion.Euler(0, 0, 90); }

        public void Interact(HunterAvatar who) => TakeRpc(who.NetworkObject);
        [Rpc(SendTo.Server)] void TakeRpc(NetworkObjectReference r)
        {
            if (!IsSpawned || !r.TryGet(out var o) || !o.TryGetComponent<HunterArsenal>(out var a) || Vector3.Distance(o.transform.position, transform.position) > 5) return;
            if (ammo) { if (!a.GiveAmmo()) return; } else { var old = a.Give(kind.Value, clip, reserve); if (old.kind == WeaponDef.Drum && MatchManager.Instance) { MatchManager.Instance.PutDown(old, transform.position); TakenRpc(transform.position); NetworkObject.Despawn(); return; } if (!old.Empty) { clip = old.clip; reserve = old.reserve; kind.Value = old.kind; TakenRpc(transform.position); return; } }
            TakenRpc(transform.position); NetworkObject.Despawn();
        }
        [Rpc(SendTo.ClientsAndHost)] void TakenRpc(Vector3 p) => Sfx.Play(GameConfig.Get.pickup, p, .8f, 20);
        void Update() { if (!ammo && display) display.localRotation = Quaternion.Euler(0, Mathf.Sin(Time.time * .8f) * 4, 0); }
    }
}
